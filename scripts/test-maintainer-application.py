#!/usr/bin/env python3
"""Exercise the isolated, no-submission application draft in a real browser."""
import argparse
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--built-dir", type=Path, default=Path("public"))
parser.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
parser.add_argument("--browser")
parser.add_argument("--screenshots", type=Path)
args = parser.parse_args()
root = args.built_dir.resolve()
assert (root / "apply/index.html").is_file(), "Run zola build --drafts first."
BASE = "https://wawona.io"
FAKE = "preview-contributor-46c562"

with sync_playwright() as p:
    browser = getattr(p, args.engine).launch(executable_path=args.browser,
        args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"] if args.engine == "chromium" else [])
    for theme in ("light", "dark"):
        for width in (320, 390, 768, 1440, 1780):
            ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=theme,
                                      reduced_motion="reduce", service_workers="block")
            page = ctx.new_page()
            requests, errors = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            def route(r):
                u = urlparse(r.request.url)
                requests.append((r.request.method, r.request.url, r.request.post_data or ""))
                if u.hostname != "wawona.io":
                    return r.abort()
                file = root / u.path.lstrip("/")
                if file.is_dir():
                    file /= "index.html"
                if file.is_file():
                    return r.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
                return r.fulfill(status=404, body="not found")
            page.route("**/*", route)
            page.goto(BASE + "/apply/", wait_until="domcontentloaded")
            page.locator("[data-apply-preview]").wait_for()
            page.wait_for_function("!document.querySelector('[data-apply-preview]').disabled")
            page.evaluate("document.fonts.ready")
            assert "not open" in page.locator(".apply-status").inner_text()
            assert page.locator('meta[name="robots"]').get_attribute("content") == "noindex, nofollow"
            assert page.locator(".apply-roles li").count() == 7
            assert page.locator(".apply-page form, .apply-page [name]").count() == 0
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
            widths = page.locator(".apply-field").evaluate_all(
                "els => els.map(e => e.getBoundingClientRect().width)")
            assert min(widths) > 0
            assert page.locator(".apply-page :is(input:not([type=checkbox]),select,textarea,button,summary)").evaluate_all(
                "els => els.every(e => e.getBoundingClientRect().height >= 43.5)")
            if args.screenshots and width in (390, 1440):
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.screenshots / f"{args.engine}-{theme}-{width}-overview.png")
                page.locator("#application").scroll_into_view_if_needed()
                page.evaluate("window.scrollTo(0, document.getElementById('application').getBoundingClientRect().top + window.scrollY - parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--site-chrome-offset')) - 18)")
                page.screenshot(path=args.screenshots / f"{args.engine}-{theme}-{width}-form.png")
            preview = page.locator("[data-apply-preview]")
            reset = page.locator("[data-apply-reset]")
            preview.click()
            assert page.locator("#apply-name").evaluate("e=>e===document.activeElement")
            assert "Complete the required" in page.locator("[data-apply-feedback]").inner_text()
            page.locator("#apply-name").fill(FAKE)
            page.locator("#apply-name").press("Enter")
            assert page.url == BASE + "/apply/"
            page.locator("#apply-email").fill("not-an-email")
            page.locator("#apply-role").select_option("Apple platforms")
            for field in ("skills", "verification", "intent"):
                page.locator("#apply-" + field).fill("Fictional example " + FAKE)
            page.locator("#apply-privacy").check()
            preview.click()
            assert page.locator("#apply-email").evaluate("e=>e===document.activeElement")
            page.locator("#apply-email").fill(FAKE + "@example.com")
            page.locator("#apply-public-work").fill(BASE + "/example")
            preview.click()
            assert "Preview complete" in page.locator("[data-apply-feedback]").inner_text()
            assert page.url == BASE + "/apply/"
            assert not any(FAKE in value for row in requests for value in row)
            assert not any(row[0] != "GET" for row in requests)
            assert FAKE not in page.evaluate("JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage), document.cookie])")
            reset.focus()
            page.keyboard.press("Enter")
            assert "All preview fields cleared" in page.locator("[data-apply-feedback]").inner_text()
            assert page.locator(".apply-page input:not([type=checkbox]),.apply-page textarea,.apply-page select").evaluate_all(
                "els=>els.every(e=>e.value==='')")
            assert not page.locator("#apply-privacy").is_checked()
            summary = page.locator("#draft-agreement summary")
            page.keyboard.press("Tab")
            summary.focus()
            assert summary.evaluate("e => getComputedStyle(e).outlineStyle==='solid'")
            page.keyboard.press("Enter")
            assert page.locator("#draft-agreement").get_attribute("open") is not None
            page.keyboard.press("Space")
            assert page.locator("#draft-agreement").get_attribute("open") is None
            # Use actual shared SPA navigation to leave and return to the draft.
            page.locator('.apply-page a[href="/compatibility/"]').click()
            page.wait_for_url(BASE + "/compatibility/")
            page.go_back()
            page.wait_for_url(BASE + "/apply/")
            page.wait_for_function("document.querySelector('[data-apply-preview]') && !document.querySelector('[data-apply-preview]').disabled")
            assert page.locator("#apply-name").input_value() == ""
            assert not errors, errors
            print(f"{args.engine} {theme} {width}: layout, validation, local-only privacy, keyboard, reset, back PASS", flush=True)
            ctx.close()
    ctx = browser.new_context(java_script_enabled=False, service_workers="block")
    page = ctx.new_page()
    def offline(route):
        u = urlparse(route.request.url)
        file = root / u.path.lstrip("/")
        if file.is_dir():
            file /= "index.html"
        if u.hostname == "wawona.io" and file.is_file():
            return route.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
        return route.abort()
    page.route("**/*", offline)
    page.goto(BASE + "/apply/")
    assert page.locator("#apply-title").is_visible()
    assert page.locator("[data-apply-preview]").is_disabled()
    assert page.locator(".apply-page form, .apply-page [name]").count() == 0
    print(f"{args.engine} JavaScript disabled: readable and no submission PASS")
    browser.close()
