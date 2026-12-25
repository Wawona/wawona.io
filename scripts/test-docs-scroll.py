#!/usr/bin/env python3
"""Browser regression checks against a built Zola site (no network required).

Usage: python scripts/test-docs-scroll.py public --browser webkit
       python scripts/test-docs-scroll.py public --browser chromium
Requires Playwright and the selected browser. These checks prove document scroll
ownership and nested containment, not the physical iOS rubber-band animation.
"""
import argparse
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build", type=Path)
parser.add_argument("--browser", choices=("chromium", "webkit"), default="chromium")
parser.add_argument("--executable")
parser.add_argument("--screenshots", type=Path)
args = parser.parse_args()
build = args.build.resolve()
origin = "https://wawona.io"


def serve(route):
    url = urlsplit(route.request.url)
    if url.netloc != "wawona.io":
        return route.abort()
    path = (build / unquote(url.path).lstrip("/")).resolve()
    if not path.is_relative_to(build):
        return route.abort()
    if path.is_dir():
        path /= "index.html"
    if not path.is_file():
        return route.fulfill(status=404)
    return route.fulfill(path=path, content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")


def root_state(page):
    return page.evaluate("""() => ({
      root: document.scrollingElement.tagName,
      rootY: getComputedStyle(document.documentElement).overflowY,
      bodyY: getComputedStyle(document.body).overflowY,
      rootOverscroll: getComputedStyle(document.documentElement).overscrollBehaviorY,
      bodyOverscroll: getComputedStyle(document.body).overscrollBehaviorY,
      bodyClient: document.body.clientHeight,
      bodyScroll: document.body.scrollHeight,
      width: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
      max: document.documentElement.scrollHeight - window.innerHeight,
    })""")


def assert_page_scroll(page, path):
    page.goto(origin + path, wait_until="domcontentloaded")
    page.wait_for_timeout(400)
    state = root_state(page)
    assert state["root"] == "HTML", (path, state)
    assert state["rootY"] == "scroll", (path, state)
    assert state["bodyY"] == "visible", (path, state)
    assert state["rootOverscroll"] == state["bodyOverscroll"] == "auto", (path, state)
    assert state["bodyScroll"] <= state["bodyClient"] + 1, (path, state)
    assert state["scrollWidth"] <= state["width"] + 1, (path, state)
    assert state["max"] > 10, (path, state)
    for request, expected in ((-500, 0), (state["max"] + 500, state["max"]), (0, 0)):
        page.evaluate("y => window.scrollTo(0, y)", request)
        page.wait_for_timeout(150)
        actual = page.evaluate("window.scrollY")
        assert abs(actual - expected) <= 1, (path, request, expected, actual)
    print(path, state)


def assert_nested(page, selector, *, wheel=True):
    panel = page.locator(selector)
    box = panel.bounding_box()
    assert box and box["height"] > 25
    state = panel.evaluate("""el => ({overflow: getComputedStyle(el).overflowY,
       containment: getComputedStyle(el).overscrollBehaviorY,
       available: el.scrollHeight - el.clientHeight})""")
    assert state["overflow"] == "auto" and state["containment"] == "contain", state
    assert state["available"] > 10, state
    # Wheel within the bounded panel: the panel must move; the viewport must not.
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + min(box["height"] / 2, 100))
    before = page.evaluate("window.scrollY")
    panel.evaluate("el => el.scrollTop = 0")
    if not wheel:
        # Playwright does not inject wheels into mobile WebKit. Confirm
        # this real mobile context has the same containment and scroll range;
        # the narrow non-mobile context below exercises actual wheel events.
        panel.evaluate("el => el.scrollTop = 200")
        assert panel.evaluate("el => el.scrollTop") > 0, state
        assert abs(page.evaluate("window.scrollY") - before) <= 1
        print(selector, state, "mobile WebKit controlled scroll isolated")
        return
    page.mouse.wheel(0, 200)
    page.wait_for_timeout(200)
    assert panel.evaluate("el => el.scrollTop") > 0, state
    assert abs(page.evaluate("window.scrollY") - before) <= 1
    # At the lower boundary, another gesture must not chain to the root.
    panel.evaluate("el => el.scrollTop = el.scrollHeight")
    page.mouse.wheel(0, 500)
    page.wait_for_timeout(200)
    assert abs(page.evaluate("window.scrollY") - before) <= 1, (selector, before, page.evaluate("window.scrollY"))
    print(selector, state, "nested wheel and boundary contained")


with sync_playwright() as pw:
    browser = getattr(pw, args.browser).launch(headless=True, executable_path=args.executable)
    print(args.browser, browser.version)
    phone = pw.devices["iPhone 13"].copy()
    phone.pop("default_browser_type", None)
    profiles = [("phone", phone), ("desktop", {"viewport": {"width": 1440, "height": 700}})]
    if args.browser == "webkit":
        profiles.append(("narrow-wheel", {"viewport": phone["viewport"]}))
    for label, options in profiles:
        context = browser.new_context(**options, reduced_motion="reduce")
        context.route("**/*", serve)
        page = context.new_page()
        for path in ("/docs/", "/docs/contributor/protocols/", "/faq/"):
            assert_page_scroll(page, path)
        page.goto(origin + "/docs/contributor/protocols/", wait_until="domcontentloaded")
        page.wait_for_timeout(400)
        page.evaluate("window.scrollTo(0, 400)")
        page.wait_for_timeout(250)
        geometry = page.evaluate("""() => ({scroll: window.scrollY,
           nav: document.querySelector('.site-top').getBoundingClientRect().bottom,
           prev: document.querySelector('.docs-prevnext').getBoundingClientRect().top,
           chromeOffset: parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--site-chrome-offset'))})""")
        assert geometry["scroll"] >= 399 and abs(geometry["nav"] - geometry["prev"]) <= 3, geometry
        print(label, "sticky chrome", geometry)
        page.evaluate("window.scrollTo(0,0)")
        if label in ("phone", "narrow-wheel"):
            page.locator(".docs-nav-menu-btn").click()
            page.wait_for_timeout(500)
            assert page.locator(".docs-nav-menu-btn").get_attribute("aria-expanded") == "true"
            assert_nested(page, ".docs-nav-links.active", wheel=not (args.browser == "webkit" and label == "phone"))
            page.locator(".docs-nav-menu-btn").click()
            page.wait_for_timeout(500)
            assert page.locator(".docs-nav-menu-btn").get_attribute("aria-expanded") == "false"
        else:
            assert_nested(page, ".docs-sidebar")
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=args.screenshots / f"docs-{args.browser}-{label}.png")
        page.goto(origin + "/", wait_until="domcontentloaded")
        heading = " ".join(page.locator(".lp-hero-title").inner_text().split())
        assert heading == "A Wayland Compositor for All Operating Systems", heading
        if args.screenshots:
            page.wait_for_timeout(800)
            page.screenshot(path=args.screenshots / f"home-{args.browser}-{label}.png")
        context.close()
    browser.close()
