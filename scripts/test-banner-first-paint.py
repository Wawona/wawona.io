#!/usr/bin/env python3
"""Verify the shared donation banner while actual HTML and Inter are incomplete."""
import argparse
import http.server
import json
import os
import pathlib
import re
import threading

from playwright.sync_api import sync_playwright


SAMPLE = """() => {
    const banner = document.querySelector('.donate-banner');
    const nav = document.querySelector('.site-top nav');
    if (!banner || !nav) return null;
    const lead = banner.querySelector('.donate-banner-lead');
    const goal = banner.querySelector('.donate-banner-goal');
    const actions = banner.querySelector('.donate-banner-actions');
    const rect = e => {
        if (!e) return []; // unavailable donation progress has no numeric bar
        const r = e.getBoundingClientRect();
        return [r.x, r.y, r.width, r.height];
    };
    const textWidths = e => {
        const widths = [];
        const walker = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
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
        display: getComputedStyle(banner).display,
        off: document.documentElement.classList.contains('donate-banner-off'),
        onDonate: document.documentElement.classList.contains('on-donate'),
        banner: rect(banner), nav: rect(nav), lead: rect(lead), goal: rect(goal),
        actions: rect(actions), go: rect(banner.querySelector('.donate-banner-go')),
        dismiss: rect(banner.querySelector('.donate-banner-dismiss')),
        progress: rect(banner.querySelector('.donate-banner-progress')),
        leadText: textWidths(lead), goalText: textWidths(goal), actionsText: textWidths(actions),
        scrollWidth: document.documentElement.scrollWidth, width: innerWidth,
        critical: [...document.fonts].filter(f => f.family.includes('Wawona Banner'))
                                    .map(f => [f.family, f.status]),
    };
}"""
OBSERVE = """() => {
    window.bannerFrames = [];
    window.bannerCLS = null;
    if (window.PerformanceObserver?.supportedEntryTypes?.includes('layout-shift')) {
        window.bannerCLS = 0;
        new PerformanceObserver(list => {
            for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.bannerCLS += entry.value;
        }).observe({type:'layout-shift', buffered:true});
    }
    const sample = %s;
    function frame() {
        const result = sample();
        if (result) window.bannerFrames.push(result);
        if (window.bannerFrames.length < 240) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
}""" % SAMPLE

LATIN_FONT = "/UcCo3FwrK3iLTcviYwY.woff2"


def serve(root, stall):
    release = threading.Event()
    waiting = threading.Event()
    complete = threading.Event()
    font_waiting = threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, *_):
            pass

        def end_headers(self):
            if stall and self.path.split("?", 1)[0].endswith(LATIN_FONT):
                self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if stall and path.endswith(LATIN_FONT):
                font_waiting.set()
                release.wait(20)
            file = root / path.lstrip("/")
            if path.endswith("/"):
                file = file / "index.html"
            if not (path.endswith("/") or path.endswith(".html")) or not file.is_file():
                return super().do_GET()
            data = file.read_bytes()
            if b'donate-banner-lead' not in data or b'<aside' not in data:
                return super().do_GET()
            data = data.replace(b"https://wawona.io", origin.encode())
            data = data.replace(b"http://127.0.0.1:8872", origin.encode())
            start = data.index(b"donate-banner-lead", data.index(b"<body"))
            end = data.index(b"</nav>", start) + len(b"</nav>")
            # The shared site-top has all real markup and styles; the page
            # content and hydration tail are still withheld.
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(data[:end])
                self.wfile.flush()
                waiting.set()
                release.wait(20)
                self.wfile.write(data[end:])
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                complete.set()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, origin, release, waiting, complete, font_waiting


def geometry_equal(a, b):
    for key in ("display", "off", "onDonate"):
        if a[key] != b[key]:
            return False
    for key in ("banner", "nav", "lead", "goal", "actions", "go", "dismiss", "progress",
                "leadText", "goalText", "actionsText"):
        if len(a[key]) != len(b[key]) or any(abs(x - y) > 1 for x, y in zip(a[key], b[key])):
            return False
    return True


def full_inter_oracle(page, final):
    page.evaluate("""() => document.querySelector('.donate-banner').style.fontFamily = 'var(--text-font)'""")
    full = page.evaluate(SAMPLE)
    page.evaluate("""() => document.querySelector('.donate-banner').style.removeProperty('font-family')""")
    assert geometry_equal(full, final), (full, final)


def routes_with_banner(root):
    paths = []
    for file in sorted(root.rglob("*.html")):
        markup = file.read_bytes()
        if b'id=donationBanner' not in markup and b'id="donationBanner"' not in markup:
            continue
        if file.name == "index.html":
            relative = file.parent.relative_to(root).as_posix()
            paths.append("/" if relative == "." else "/" + relative + "/")
        else:
            paths.append("/" + file.relative_to(root).as_posix())
    return paths


def dynamic_values_oracle(page):
    """Exercise tabular digits at three hypothetical amounts; restore actual copy."""
    originals = page.evaluate("""() => [
        document.querySelector('.donate-banner-goal-raised').textContent,
        document.querySelector('.donate-banner-goal-left').textContent
    ]""")
    try:
        for raised, left in (("$0 of $50,000 raised", "$50,000 to go"),
                             ("$12,345.67 of $50,000 raised", "$37,654.33 to go"),
                             ("$50,000 of $50,000 raised", "$0 to go")):
            page.evaluate("""v => {
                document.querySelector('.donate-banner-goal-raised').textContent = v[0];
                document.querySelector('.donate-banner-goal-left').textContent = v[1];
            }""", [raised, left])
            full_inter_oracle(page, page.evaluate(SAMPLE))
    finally:
        page.evaluate("""v => {
            document.querySelector('.donate-banner-goal-raised').textContent = v[0];
            document.querySelector('.donate-banner-goal-left').textContent = v[1];
        }""", originals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built-dir", type=pathlib.Path, default=pathlib.Path("public"))
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--browser")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--stall-inter", action="store_true")
    parser.add_argument("--screenshots", type=pathlib.Path)
    parser.add_argument("--widths", default="320,344,360,375,390,414,430")
    parser.add_argument("--themes", default="light,dark")
    parser.add_argument("--routes", default="/")
    parser.add_argument("--all-routes", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--max-cls", type=float, help="Bound cumulative layout shift where the browser exposes it")
    parser.add_argument("--hidden", action="store_true")
    parser.add_argument("--dismiss-click", action="store_true", help="Click Not now and prove no banner flash on subsequent refresh")
    parser.add_argument("--oracle", action="store_true")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    root = args.built_dir.resolve()
    paths = routes_with_banner(root) if args.all_routes else args.routes.split(",")
    assert paths, "No actual routes with donation banner found"
    widths = [int(w) for w in args.widths.split(",")]
    themes = args.themes.split(",")
    # Capture the deliberately incomplete document instead of waiting for
    # the pinned Playwright screenshot helper's document.fonts.ready.
    os.environ["PW_TEST_SCREENSHOT_NO_FONTS_READY"] = "1"
    server, origin, release, waiting, complete, font_waiting = serve(root, args.stall_inter)
    records = []
    try:
        with sync_playwright() as pw:
            options = {"executable_path": args.browser} if args.browser else {}
            if args.engine == "chromium":
                options["args"] = ["--no-sandbox", "--disable-dev-shm-usage"]
            browser = getattr(pw, args.engine).launch(**options)
            try:
                for path in paths:
                    for width in widths:
                        for theme in themes:
                            context = browser.new_context(
                                viewport={"width": width, "height": 844},
                                device_scale_factor=1, color_scheme=theme, has_touch=width < 769,
                                **({"is_mobile": width < 769} if args.engine != "firefox" else {}),
                            )
                            context.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"),
                                          lambda route: route.abort())
                            if args.hidden:
                                context.add_init_script("""try { localStorage.setItem('wawonaDonateBanner',
                                    JSON.stringify({dismissedAt: Date.now(), lastSeen: Date.now()})) } catch {}""")
                            page = context.new_page()
                            page.add_init_script(f"({OBSERVE})()")
                            for run in range(args.runs):
                                release.clear()
                                waiting.clear()
                                complete.clear()
                                font_waiting.clear()
                                hidden = args.hidden or path == "/donate/" or path.startswith("/donate/")
                                capture = args.screenshots and path == "/" and width in (320, 390, 1440) and run == 0
                                try:
                                    if run:
                                        page.reload(wait_until="commit")
                                    else:
                                        page.goto(origin + path, wait_until="commit")
                                    assert waiting.wait(5), "Shared banner HTML prefix not sent"
                                    page.wait_for_function("window.bannerFrames?.length >= 2")
                                    if args.stall_inter and not hidden:
                                        assert font_waiting.wait(5), "Latin Inter request not observed"
                                    if capture:
                                        page.wait_for_timeout(280)
                                        page.screenshot(
                                            path=str(args.screenshots / f"{args.engine}-{theme}-{width}-prefix.png"),
                                            animations="allow", timeout=5000,
                                        )
                                    frames = page.evaluate("window.bannerFrames.slice()")
                                    assert page.evaluate("document.readyState") == "loading"
                                    assert not complete.is_set()
                                    release.set()
                                    page.wait_for_load_state("load")
                                    page.wait_for_function("document.fonts.status === 'loaded'")
                                    final = page.evaluate(SAMPLE)
                                    assert (final["display"] == "none") == hidden, final
                                    assert all((m["display"] == "none") == hidden for m in frames), (frames, final)
                                    shifts = sum(not geometry_equal(m, final) for m in frames)
                                    layout_keys = ("banner", "nav", "lead", "goal", "actions", "go", "dismiss", "progress")
                                    layout_delta = max((abs(x-y) for frame in frames for key in layout_keys
                                                        for x,y in zip(frame[key],final[key])), default=0)

                                    if args.strict:
                                        assert shifts == 0, (frames, final)
                                        if width <= 767 and not hidden:
                                            assert frames[0]["critical"] and all(
                                                status == "loaded" for _, status in frames[0]["critical"]
                                            ), frames[0]
                                    cls = page.evaluate("window.bannerCLS")
                                    if args.max_cls is not None and cls is not None:
                                        assert cls <= args.max_cls, (path, width, cls)
                                    if args.oracle and not hidden:
                                        full_inter_oracle(page, final)
                                        if path == "/" and run == 0:
                                            dynamic_values_oracle(page)
                                    record = {
                                        "route": path, "width": width, "theme": theme, "refresh": run,
                                        "hidden": hidden, "frames": len(frames), "shifts": shifts, "cls": cls, "layout_max_delta": layout_delta,
                                        "first": frames[0], "final": final,
                                    }
                                    records.append(record)
                                    print(json.dumps(record, separators=(",", ":")), flush=True)
                                    if capture:
                                        page.screenshot(
                                            path=str(args.screenshots / f"{args.engine}-{theme}-{width}-settled.png"),
                                            animations="allow",
                                        )
                                finally:
                                    release.set()
                                    complete.wait(5)
                            if args.dismiss_click and not args.hidden and not path.startswith("/donate/"):
                                # Real user action, same persistence mechanism; no synthetic
                                # dismissal state in this context.
                                page.locator('.donate-banner-dismiss').click()
                                page.wait_for_function("getComputedStyle(document.querySelector('.donate-banner')).display === 'none'")
                                assert page.evaluate("JSON.parse(localStorage.getItem('wawonaDonateBanner')).dismissedAt > 0")
                                release.clear()
                                waiting.clear()
                                complete.clear()
                                try:
                                    page.reload(wait_until="commit")
                                    assert waiting.wait(5)
                                    page.wait_for_function("window.bannerFrames?.length >= 2")
                                    frames = page.evaluate("window.bannerFrames.slice()")
                                    assert not complete.is_set()
                                    assert all(m["display"] == "none" and m["off"] for m in frames), frames
                                    release.set()
                                    page.wait_for_load_state("load")
                                    final = page.evaluate(SAMPLE)
                                    assert final["display"] == "none" and final["off"], final
                                    assert all(geometry_equal(m, final) for m in frames), (frames, final)
                                    print(f"Actual dismissal click persisted across refresh: {path} {width} {theme}", flush=True)
                                finally:
                                    release.set()
                                    complete.wait(5)
                            context.close()
            finally:
                browser.close()
    finally:
        release.set()
        server.shutdown()
        server.server_close()
    print(f"{len(records)} actual banner samples; geometry shifts: {sum(r['shifts'] for r in records)}")


if __name__ == "__main__":
    main()
