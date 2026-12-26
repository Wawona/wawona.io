#!/usr/bin/env python3
"""Christmas-only browser evidence. All dates are fixed explicit civil dates."""
import argparse
import gzip
import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright

UTC = timezone.utc
ORIGIN = "https://wawona.io"
SEASONAL = ("/js/christmas.js", "/css/christmas.css")
SELECTORS = "#christmas-bow, #christmas-snow, #christmas-snow-toggle"
GEOMETRY = """() => {
    const rect = s => {const r=document.querySelector(s).getBoundingClientRect();return [r.x,r.y,r.width,r.height]};
    // The preexisting hero entrance animates translateY; compare the real
    // layout coordinates independently of the compositor's animation clock.
    const hero = document.querySelector('.lp-hero-title');
    const h = hero.getBoundingClientRect();
    let layoutY = 0;
    for (let e = hero; e; e = e.offsetParent) layoutY += e.offsetTop;
    return {logo:rect('.site-nav .logo'), nav:rect('.site-nav'), hero:[h.x,layoutY,h.width,h.height],
            client:document.documentElement.clientWidth, scroll:document.documentElement.scrollWidth};
}"""


def fixture(ctx, root, requests):
    def serve(route):
        u = urlsplit(route.request.url)
        if u.hostname != "wawona.io":
            return route.abort()
        r = (root / unquote(u.path).lstrip("/")).resolve()
        if not r.is_relative_to(root):
            return route.abort()
        if r.is_dir():
            r /= "index.html"
        requests.append(u.path)
        if not r.is_file():
            return route.fulfill(status=404)
        route.fulfill(path=r, content_type=mimetypes.guess_type(r)[0] or "application/octet-stream")
    ctx.route("**/*", serve)


def start(browser, args, width, theme, zone, when, *, reduced=False):
    ctx = browser.new_context(viewport={"width": width, "height": 844}, color_scheme=theme,
                              timezone_id=zone, has_touch=width < 500,
                              reduced_motion="reduce" if reduced else "no-preference")
    requests, errors = [], []
    fixture(ctx, args.build, requests)
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.clock.install(time=when)
    page.goto(ORIGIN + "/", wait_until="load")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(1000)
    return ctx, page, requests, errors


def absent(page, requests):
    assert page.locator(SELECTORS).count() == 0
    assert not any(x in SEASONAL for x in requests), requests


def active(page, reduced=False):
    page.locator("#christmas-bow").wait_for(state="visible")
    assert page.locator(SELECTORS).count() == 3
    assert page.locator("#christmas-bow").get_attribute("aria-hidden") == "true"
    assert page.locator("#christmas-snow").get_attribute("aria-hidden") == "true"
    assert page.locator("#christmas-snow").evaluate("e=>getComputedStyle(e).pointerEvents") == "none"
    if reduced:
        assert not page.locator("#christmas-snow").is_visible()
        assert not page.locator("#christmas-snow-toggle").is_visible()
        assert page.locator("#christmas-snow").evaluate("e=>e.getAnimations({subtree:true}).length") == 0
    else:
        page.locator("#christmas-snow-toggle").wait_for(state="visible")
        assert page.locator("#christmas-snow").evaluate("e=>e.getAnimations({subtree:true}).length") == 2
        assert page.locator("#christmas-snow-toggle").get_attribute("aria-pressed") == "false"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=Path("public"))
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--browser")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    args.build = args.build.resolve()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    # Inline gate is the only normal-day addition; no external seasonal requests.
    gate = Path("templates/partials/christmas.html").read_bytes()
    assert len(gate) <= 1500 and len(gzip.compress(gate)) <= 750
    results = []
    with sync_playwright() as p:
        opts = {"executable_path":args.browser} if args.browser else {}
        if args.engine == "chromium":
            opts["args"] = ["--no-sandbox", "--disable-dev-shm-usage"]
        browser = getattr(p, args.engine).launch(**opts)
        try:
            for width in (390, 1280):
                for theme in ("light", "dark"):
                    ctx, page, requests, errors = start(browser, args, width, theme, "America/Los_Angeles",
                                                        datetime(2026, 12, 24, 18, tzinfo=UTC))
                    absent(page, requests)
                    ordinary = page.evaluate(GEOMETRY)
                    assert not errors, errors
                    ctx.close()
                    ctx, page, requests, errors = start(browser, args, width, theme, "America/Los_Angeles",
                                                        datetime(2026, 12, 25, 18, tzinfo=UTC))
                    active(page)
                    assert page.evaluate(GEOMETRY) == ordinary, (ordinary, page.evaluate(GEOMETRY))
                    assert all(x in requests for x in SEASONAL)
                    assert page.locator(".lp-hero-actions a").first.evaluate("""e => {
                        const r=e.getBoundingClientRect();
                        return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                    }""")
                    transform = page.locator("#christmas-snow").evaluate("e=>getComputedStyle(e,'::before').transform")
                    # A compositor frame may be delayed by hosted runner scheduling.
                    # Require an actual computed transform change within a bounded wait,
                    # rather than assuming a painted frame precisely after 250 ms.
                    page.wait_for_function(
                        "before=>getComputedStyle(document.querySelector('#christmas-snow'),'::before').transform!==before",
                        arg=transform, timeout=2000, polling=50,
                    )
                    if args.screenshots:
                        page.wait_for_function('() => document.querySelector(".lp-hero-title").getAnimations().every(a=>a.playState==="finished")', timeout=10000)
                        page.screenshot(path=args.screenshots / f"{args.engine}-{width}-{theme}.png", animations="allow")
                    toggle = page.locator("#christmas-snow-toggle")
                    toggle.press("Enter")
                    assert toggle.get_attribute("aria-pressed") == "true"
                    assert not page.locator("#christmas-snow").is_visible()
                    toggle.click()
                    assert toggle.get_attribute("aria-pressed") == "false"
                    # Simulate visibility events deterministically; headless browsers do not
                    # reliably make background tabs hidden. This checks handler behavior.
                    page.evaluate("""() => {
                        Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
                        document.dispatchEvent(new Event('visibilitychange'));
                    }""")
                    assert not page.locator("#christmas-snow").is_visible()
                    page.evaluate("""() => {
                        delete document.hidden;
                        document.dispatchEvent(new Event('visibilitychange'));
                    }""")
                    assert page.locator("#christmas-snow").is_visible()
                    page.evaluate("window.christmasDocumentKey = Math.random()")
                    key = page.evaluate("christmasDocumentKey")
                    if width < 500:
                        page.locator(".mobile-menu-btn").tap()
                        page.wait_for_timeout(450)
                        page.locator('.site-nav a[href="/docs/"]').first.tap()
                    else:
                        page.locator('.site-nav a[href="/docs/"]').first.click()
                    page.wait_for_url("**/docs/")
                    assert page.evaluate("christmasDocumentKey") == key
                    assert page.locator(SELECTORS).count() == 3
                    assert requests.count(SEASONAL[0]) == requests.count(SEASONAL[1]) == 1
                    page.go_back()
                    page.wait_for_url(ORIGIN + "/")
                    assert page.evaluate("christmasDocumentKey") == key
                    assert page.locator(SELECTORS).count() == 3
                    assert not errors, errors
                    results.append({"width":width,"theme":theme,"normalGeometry":ordinary,"animations":2,
                                    "sameDocument":True,"seasonalRequests":2,"zeroNormalRequests":True})
                    ctx.close()
            # The same instant belongs to different local civil dates.
            for zone, when, expected in (
                ("America/Los_Angeles", datetime(2026,12,25,1,tzinfo=UTC), False),
                ("Asia/Tokyo", datetime(2026,12,25,1,tzinfo=UTC), True),
                ("Pacific/Kiritimati", datetime(2027,12,24,10,tzinfo=UTC), True),
                ("UTC", datetime(2026,12,26,12,tzinfo=UTC), False),
                ("UTC", datetime(2027,1,1,12,tzinfo=UTC), False),
            ):
                ctx, page, requests, errors = start(browser,args,390,"dark",zone,when,reduced=True)
                if expected: active(page, reduced=True)
                else: absent(page, requests)
                assert not errors, errors
                ctx.close()
            # Actual timer crossing both midnights; no reload or test-only site hook.
            ctx, page, requests, errors = start(browser,args,390,"dark","UTC",
                                                datetime(2026,12,24,23,59,50,tzinfo=UTC))
            absent(page,requests)
            page.clock.fast_forward(15000)
            active(page)
            page.clock.set_system_time(datetime(2026,12,25,23,59,50,tzinfo=UTC))
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.clock.fast_forward(15000)
            page.locator("#christmas-bow").wait_for(state="detached")
            assert page.locator(SELECTORS).count() == 0
            assert not page.locator('link[href="/css/christmas.css"]').count()
            assert not errors, errors
            ctx.close()
        finally:
            browser.close()
    print(json.dumps({"engine":args.engine,"profiles":results,"civilTimeCases":5,
                      "midnightEntryExit":True,"reducedMotion":True,"inlineGateBytes":len(gate),
                      "inlineGateGzip":len(gzip.compress(gate))},indent=2))
if __name__ == "__main__":
    main()
