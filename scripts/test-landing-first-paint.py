#!/usr/bin/env python3
"""Regression test: the real landing page must be styled even while the HTML streams."""
import argparse
import http.server
import json
import os
import pathlib
import re
import threading
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


SAMPLE = """() => {
    const hero = document.querySelector('.lp-hero-inner');
    const title = document.querySelector('.lp-hero-title');
    const actions = document.querySelector('.lp-hero-actions');
    const sub = document.querySelector('.lp-hero-sub');
    const button = document.querySelector('.lp-btn-primary');
    const slide = document.querySelector('.lp-showcase-slide:not(.active)');
    if (!hero || !title || !actions || !sub || !button || !slide) return null;
    const rect = hero.getBoundingClientRect();
    const buttonRect = button.getBoundingClientRect();
    const transform = getComputedStyle(actions).transform;
    const dy = transform === 'none' ? 0 : new DOMMatrixReadOnly(transform).m42;
    const critical = [...document.fonts].filter(f => f.family.includes('Wawona Hero Title') || f.family.includes('Wawona Banner Critical'));
    const textWidths = element => {
        const widths = [];
        const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
        for (let node; (node = walker.nextNode());) {
            if (!node.textContent.trim()) continue;
            const range = document.createRange();
            range.selectNodeContents(node);
            for (const r of range.getClientRects()) if (r.width > 0) widths.push(r.width);
        }
        return widths;
    };

    return {
        time: performance.now(),
        homeClass: document.documentElement.classList.contains('layout-home'),
        titleWidth: title.offsetWidth,
        titleHeight: title.offsetHeight,
        titleHeightPx: title.getBoundingClientRect().height,
        subHeight: sub.offsetHeight,
        subHeightPx: sub.getBoundingClientRect().height,
        ctaTop: actions.offsetTop,
        ctaTopPx: actions.getBoundingClientRect().top - rect.top - dy,
        criticalFaces: critical.map(f => ({family: f.family, status: f.status})),
        titleLineWidths: textWidths(title),
        subLineWidths: textWidths(sub),
        align: getComputedStyle(title).textAlign,
        actions: getComputedStyle(actions).display,
        accent: getComputedStyle(title.querySelector('.lp-hero-accent')).color,
        buttonRadius: parseFloat(getComputedStyle(button).borderTopLeftRadius),
        buttonHeight: buttonRect.height,
        inactiveSlide: getComputedStyle(slide).visibility,
        inactiveOpacity: Number(getComputedStyle(slide).opacity),
        centerError: Math.abs(rect.left + rect.width / 2 - innerWidth / 2),
        scrollWidth: document.documentElement.scrollWidth,
        width: innerWidth,
    };
}"""
OBSERVE = """() => {
    window.landingFrames = [];
    const sample = %s;
    function frame() {
        const result = sample();
        if (result) window.landingFrames.push(result);
        if (window.landingFrames.length < 240) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
}""" % SAMPLE


def metrics_ok(m):
    return (m["align"] == "center" and m["actions"] == "flex"
            and m["buttonRadius"] >= 8 and m["buttonHeight"] >= 32
            and m["inactiveSlide"] == "hidden" and m["inactiveOpacity"] == 0
            and m["centerError"] <= 1 and m["scrollWidth"] <= m["width"] + 1)


def serve(root, stall_inter):
    release = threading.Event()
    waiting = threading.Event()
    completed = threading.Event()
    font_waiting = threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, *_):
            pass

        def end_headers(self):
            if stall_inter and self.path.split("?", 1)[0].endswith("/UcCo3FwrK3iLTcviYwY.woff2"):
                self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_GET(self):
            if stall_inter and self.path.split("?", 1)[0].endswith("/UcCo3FwrK3iLTcviYwY.woff2"):
                font_waiting.set()
                release.wait(20)
            if self.path.split("?", 1)[0] != "/":
                return super().do_GET()
            html = (root / "index.html").read_bytes()
            # Preserve all markup/stylesheet order; only redirect the fixture's
            # own production asset URLs to the local, real HTTP server.
            html = html.replace(b"https://wawona.io", origin.encode())
            html = html.replace(b"http://127.0.0.1:8872", origin.encode())
            hero = re.search(rb"<section[^>]*id=[^>]*hero-section", html)
            end = html.index(b"</section>", html.index(b"lp-showcase-footer", hero.start())) + len(b"</section>")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(html[:end])
                self.wfile.flush()
                waiting.set()
                # The test must inspect an actual render while the remainder
                # is still blocked, not an arbitrary timeout after load.
                release.wait(20)
                self.wfile.write(html[end:])
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                completed.set()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, origin, release, waiting, completed, font_waiting


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built-dir", type=pathlib.Path, default=pathlib.Path("public"))
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--browser")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--screenshots", type=pathlib.Path)
    parser.add_argument("--expect-broken", action="store_true", help="Confirm the baseline reproduces the recorded flash")
    parser.add_argument("--expect-late-home", action="store_true", help="Reproduce the earlier late layout-home class")
    parser.add_argument("--stall-inter", action="store_true", help="Hold the actual local Latin Inter font until the first-paint sample")
    parser.add_argument("--require-font-parity", action="store_true", help="Require stable fractional heading/subtitle/CTA geometry from every sampled frame")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least one")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    source = (args.built_dir / "index.html").read_bytes()
    hero = re.search(rb"<section[^>]*id=[^>]*hero-section", source)
    style = re.search(rb"\.lp-hero-inner\s*\{", source)
    assert hero and style, "landing markup or stylesheet missing"
    assert (style.start() > hero.start()) == args.expect_broken, "unexpected stylesheet / hero parser order"
    server, origin, release, waiting, completed, font_waiting = serve(args.built_dir.resolve(), args.stall_inter)
    records = []
    # The pinned Playwright screenshot helper normally waits for
    # document.fonts.ready; Firefox and WebKit cannot resolve that promise
    # while the parser is intentionally blocked on the HTML tail.
    # Capture the actual in-progress document without that helper wait.
    # The final capture still explicitly waits for fonts after releasing it.
    os.environ["PW_TEST_SCREENSHOT_NO_FONTS_READY"] = "1"
    try:
        with sync_playwright() as pw:
            engine = getattr(pw, args.engine)
            options = {"executable_path": args.browser} if args.browser else {}
            if args.engine == "chromium":
                options["args"] = ["--no-sandbox", "--disable-dev-shm-usage"]
            browser = engine.launch(**options)
            try:
                for width, height in ((320, 693), (344, 745), (360, 780), (375, 812), (390, 844), (414, 896), (430, 932), (768, 1024), (1440, 900)):
                    for theme in ("light", "dark"):
                        context = browser.new_context(
                            viewport={"width": width, "height": height},
                            color_scheme=theme,
                            device_scale_factor=1, has_touch=width < 769,
                            **({"is_mobile": width < 769} if args.engine != "firefox" else {}),
                        )
                        # Only real local assets are allowed, no external requests.
                        context.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda route: route.abort())
                        page = context.new_page()
                        page.add_init_script(f"({OBSERVE})()")
                        for run in range(args.runs):
                            release.clear()
                            waiting.clear()
                            completed.clear()
                            font_waiting.clear()
                            try:
                                if run:
                                    page.reload(wait_until="commit")
                                else:
                                    page.goto(origin, wait_until="commit")
                                assert waiting.wait(5), "HTTP prefix not sent"
                                page.wait_for_function("window.landingFrames?.length >= 2")
                                if args.stall_inter:
                                    assert font_waiting.wait(5), "Inter font was not actually requested"
                                if run == 0 and width in (320, 390) and args.screenshots:
                                    # Allow the intentional hero entrance animation to
                                    # progress, while the HTML tail is still withheld.
                                    page.wait_for_timeout(280)
                                    page.screenshot(path=str(args.screenshots / f"{args.engine}-{theme}-{width}-prefix.png"),
                                                    animations="allow", timeout=5000)
                                initial = page.evaluate("window.landingFrames.slice()")
                                assert page.evaluate("document.readyState") == "loading", "tail already parsed"
                                assert not completed.is_set(), "stream finished before inspection"
                                release.set()
                                page.wait_for_load_state("load")
                                page.wait_for_function("document.querySelector('.lp-hero-title') && document.fonts.status === 'loaded'")
                                page.wait_for_function("""() => {
                                    const slide = document.querySelector('.lp-showcase-slide:not(.active)');
                                    const s = getComputedStyle(slide);
                                    return s.visibility === 'hidden' && Number(s.opacity) === 0;
                                }""")
                                final = page.evaluate(SAMPLE)
                                first = initial[0]
                                assert metrics_ok(final), final
                                prefix_ok = all(metrics_ok(m) for m in initial)
                                if args.expect_broken:
                                    assert not prefix_ok and first["align"] != "center", first
                                else:
                                    assert prefix_ok, initial
                                    assert first["accent"] == final["accent"], (first, final)
                                    assert abs(first["buttonHeight"] - final["buttonHeight"]) <= 1, (first, final)
                                    assert abs(first["centerError"] - final["centerError"]) <= 1, (first, final)
                                if args.expect_broken:
                                    pass  # The legacy baseline predates both first-paint fixes.
                                elif args.expect_late_home:
                                    assert not first["homeClass"] and final["homeClass"], (first, final)
                                    if width <= 430:
                                        assert abs(first["titleWidth"] - final["titleWidth"]) > 1, (first, final)
                                else:
                                    assert final["homeClass"] and all(m["homeClass"] for m in initial), (initial, final)
                                    assert all(abs(m["titleWidth"] - final["titleWidth"]) <= 1 for m in initial), (initial, final)
                                # Font swap may independently change line wrapping. Record it
                                # rather than misrepresent this layout-class fix as font parity.
                                font_shifts = sum(abs(m["titleHeightPx"] - final["titleHeightPx"]) > 1
                                                  or abs(m["subHeightPx"] - final["subHeightPx"]) > 1
                                                  or abs(m["ctaTopPx"] - final["ctaTopPx"]) > 1
                                                  for m in initial)
                                if args.require_font_parity:
                                    assert font_shifts == 0, (initial, final)
                                    if width <= 767:
                                        assert len(first["criticalFaces"]) == 2 and all(f["status"] == "loaded" for f in first["criticalFaces"]), first
                                        # The critical face is primary only for these exact
                                        # glyphs. Compare settled layout against full Inter
                                        # on the same browser/device, then restore.
                                        page.evaluate("""() => {
                                            document.querySelector('.lp-hero-title').style.fontFamily = 'var(--header-font)';
                                            document.querySelector('.lp-hero-sub').style.fontFamily = 'var(--text-font)';
                                        }""")
                                        oracle = page.evaluate(SAMPLE)
                                        page.evaluate("""() => {
                                            document.querySelector('.lp-hero-title').style.removeProperty('font-family');
                                            document.querySelector('.lp-hero-sub').style.removeProperty('font-family');
                                        }""")
                                        for key in ("titleHeightPx", "subHeightPx", "ctaTopPx", "titleWidth"):
                                            assert abs(oracle[key] - final[key]) <= 1, (key, oracle, final)
                                        for key in ("titleLineWidths", "subLineWidths"):
                                            assert len(oracle[key]) == len(final[key]), (key, oracle, final)
                                            assert all(abs(a - b) <= 1 for a,b in zip(oracle[key], final[key])), (key, oracle, final)
                                records.append({"engine": args.engine, "width": width, "theme": theme,
                                                "refresh": run, "prefixFrames": len(initial), "fontShiftFrames": font_shifts,
                                                "prefix": first, "final": final, "pass": prefix_ok})
                                print(json.dumps(records[-1], separators=(",", ":")))
                                if run == 0 and width in (320, 390) and args.screenshots:
                                    page.wait_for_timeout(950)
                                    page.screenshot(path=str(args.screenshots / f"{args.engine}-{theme}-{width}-settled.png"))
                            finally:
                                release.set()
                                completed.wait(5)
                        # Current routing deliberately uses a document navigation
                        # to/from home. Preserve the home link and allow either
                        # safe routing path if the shared router changes later.
                        link = page.locator(".lp-hero-actions .lp-btn-ghost")
                        destination = urljoin(origin, link.get_attribute("href"))
                        link.click()
                        page.wait_for_url(destination)
                        page.wait_for_function("document.documentElement.classList.contains('layout-docs') && !document.documentElement.classList.contains('layout-home')")
                        page.locator("nav a[href='/']").first.click()
                        page.wait_for_url(origin + "/")
                        page.locator(".lp-hero-title").wait_for()
                        page.wait_for_load_state("domcontentloaded")
                        page.wait_for_function("""() => {
                            const slide = document.querySelector('.lp-showcase-slide:not(.active)');
                            return slide && getComputedStyle(slide).visibility === 'hidden';
                        }""")
                        assert metrics_ok(page.evaluate(SAMPLE))
                        assert page.evaluate("document.documentElement.classList.contains('layout-home') && !document.documentElement.classList.contains('layout-docs')")
                        context.close()
            finally:
                browser.close()
    finally:
        release.set()
        server.shutdown()
        server.server_close()
    print(f"{len(records)} paced refresh checks; expected broken={args.expect_broken}")


if __name__ == "__main__":
    main()
