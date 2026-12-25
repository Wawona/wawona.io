#!/usr/bin/env python3
"""Whole-site navigation observations, not physical display or field measurements."""
import argparse
import json
import math
import platform
import statistics
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

WAWONA = "https://wawona.io"
REPO = "https://repo.wawona.io"
PORTFOLIO = "https://www.aspauldingcode.com"
BLOCKED_MEDIA = [
    "*/api/tidal-*", "*.mp3*", "*.m4a*", "*.wav*", "*.flac*", "*.ogg*",
    "*.aac*", "*.m3u8*", "*.mid", "*.midi", "*.opus*", "*/music/*",
    "*.mp4*", "*.webm*", "*.mov*", "*spotify.com/*",
]
COLD_ROUTES = [
    (WAWONA, "/", "#spa-main"),
    (WAWONA, "/posts/", "#spa-main"),
    (WAWONA, "/docs/", "#spa-main"),
    (WAWONA, "/docs/contributor/protocols/", "#spa-main"),
    (WAWONA, "/faq/", "#spa-main"),
    (WAWONA, "/gallery/", "#spa-main"),
    (WAWONA, "/download/", "#spa-main"),
    (WAWONA, "/compatibility/", "#spa-main"),
    (WAWONA, "/compatibility/protocols/", "#spa-main"),
    (WAWONA, "/donate/", "#spa-main"),
    (REPO, "/", "body"),
    (REPO, "/search/", "#results .pkg"),
    (REPO, "/deb/", "#results .pkg"),
    (REPO, "/jailbreak/", "#results .pkg"),
    (REPO, "/termux/", "#results .pkg"),
    (REPO, "/wasm/", "#results .pkg"),
    (PORTFOLIO, "/", "h1"),
    (PORTFOLIO, "/work/wawona", "h1"),
    (PORTFOLIO, "/work/whisperer", "h1"),
]
CLICK_ROUTES = [
    (WAWONA, "/", "/docs/", "#spa-main"),
    (WAWONA, "/docs/", "/posts/", "#spa-main"),
    (WAWONA, "/docs/", "/faq/", "#spa-main"),
    (WAWONA, "/docs/", "/gallery/", "#spa-main"),
    (WAWONA, "/docs/", "/download/", "#spa-main"),
    (WAWONA, "/docs/", "/donate/", "#spa-main"),
    (WAWONA, "/compatibility/", "/compatibility/protocols/", "#spa-main"),
    (REPO, "/", "/search/", "#results .pkg"),
    (PORTFOLIO, "/", "/work/wawona", '[data-work-pane="wawona"][data-show], .split-detail h1'),
    (PORTFOLIO, "/", "/work/whisperer", '[data-work-pane="whisperer"][data-show], .split-detail h1'),
]

def setup(browser, mode):
    touch = mode == "touch"
    context = browser.new_context(
        viewport={"width": 390 if touch else 1280, "height": 844},
        has_touch=touch, is_mobile=touch, device_scale_factor=3 if touch else 1,
    )
    page = context.new_page()
    cdp = context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.setBlockedURLs", {"urls": BLOCKED_MEDIA})
    requests, transfers, errors = [], {}, []
    def request(event):
        url = urlsplit(event["request"]["url"])
        requests.append({"id": event["requestId"], "url": f"{url.scheme}://{url.netloc}{url.path}",
                         "type": event.get("type"), "initiator": event.get("initiator", {}).get("type")})
    cdp.on("Network.requestWillBeSent", request)
    cdp.on("Network.loadingFinished", lambda event: transfers.update({event["requestId"]: event.get("encodedDataLength", 0)}))
    page.on("pageerror", lambda err: errors.append(str(err)))
    context.add_init_script("""
      window.__perf = { lcp: null, shifts: 0, persisted: false };
      addEventListener('pageshow', e => { window.__perf.persisted = e.persisted; });
      try { new PerformanceObserver(list => {
          for (const e of list.getEntries()) window.__perf.lcp = e.startTime;
      }).observe({type:'largest-contentful-paint', buffered:true}); } catch {}
      try { new PerformanceObserver(list => {
          for (const e of list.getEntries()) if (!e.hadRecentInput) window.__perf.shifts += e.value;
      }).observe({type:'layout-shift', buffered:true}); } catch {}
    """)
    return context, page, requests, transfers, errors

def phase_bytes(requests, transfers):
    return sum(transfers.get(key, 0) for key in {request["id"] for request in requests})

def phase_urls(requests):
    return [{k: v for k, v in request.items() if k != "id"} for request in requests]

def ready(page, selector):
    page.locator(f":is({selector}):visible").first.wait_for(state="visible", timeout=15000)
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")

def measure_state(page):
    return page.evaluate("""() => {
      const n = performance.getEntriesByType('navigation')[0];
      return { url: location.href, ttfb: n?.responseStart, dcl: n?.domContentLoadedEventEnd, load_ms: n?.loadEventEnd,
        lcp: window.__perf?.lcp, cls: window.__perf?.shifts, bfcache: window.__perf?.persisted,
        fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime };
    }""")

def cold(browser, origin, path, selector):
    context, page, requests, transfers, errors = setup(browser, "pointer")
    try:
        start = time.monotonic()
        response = page.goto(origin + path, wait_until="domcontentloaded", timeout=30000)
        if response is None or response.status >= 400:
            raise RuntimeError(f"HTTP {response.status if response else 'no response'}")
        ready(page, selector)
        if origin == REPO and path in ("/deb/", "/jailbreak/", "/termux/", "/wasm/") and "/search/" not in page.url:
            raise RuntimeError("Legacy alias did not resolve to search")
        elapsed = (time.monotonic() - start) * 1000
        ready_requests, ready_bytes = len(requests), phase_bytes(requests, transfers)
        page.wait_for_load_state("load", timeout=30000)
        return dict(measure_state(page), ready_ms=round(elapsed, 1),
                    requests=ready_requests, encoded_bytes=ready_bytes,
                    requests_at_load=len(requests), encoded_bytes_at_load=phase_bytes(requests, transfers),
                    request_urls=phase_urls(requests), page_errors=errors)
    finally:
        context.close()

def target_link(page, origin, path, mode):
    query = f'a[href="{path}"], a[href="{origin}{path}"]'
    if origin == REPO and path == "/search/":
        query += ', a[href="search/"], a[href="./search/"]'
    # A clipped collapsed nav link can report a nonzero bounding box.
    # Explicitly open the actual mobile menu before testing its destinations.
    if mode == "touch" and origin == WAWONA and path in ("/posts/", "/docs/", "/faq/", "/gallery/", "/download/"):
        menu = page.locator(".mobile-menu-btn:visible").first
        if menu.count() and menu.get_attribute("aria-expanded") != "true":
            menu.tap(timeout=5000)
            page.locator(".site-nav .right-nav.active").wait_for(state="attached", timeout=5000)
            page.wait_for_timeout(450)
        query = f'.site-nav .right-nav a[href="{path}"]'
    links = page.locator(query)
    visible = [link for link in links.all() if link.is_visible()]
    if not visible:
        raise RuntimeError(f"No visible link to {path}")
    return visible[0]

def click(browser, origin, source, dest, selector, mode):
    context, page, requests, transfers, errors = setup(browser, mode)
    try:
        response = page.goto(origin + source, wait_until="domcontentloaded", timeout=30000)
        if response is None or response.status >= 400:
            raise RuntimeError("Source route unavailable")
        link = target_link(page, origin, dest, mode)
        link.scroll_into_view_if_needed(timeout=5000)
        intent_before_r = len(requests)
        if mode == "pointer":
            link.hover(timeout=5000)
            page.wait_for_timeout(150)
        elif mode == "keyboard":
            link.focus(timeout=5000)
            page.wait_for_timeout(150)
        # Test-only observer runs only after the actual activation event and
        # disconnects on the target URL's first DOM mutation. Hard navigations
        # replace this document, so their same-document metrics are absent.
        page.evaluate("""(target) => {
          window.__navMeasure = null;
          document.addEventListener('click', () => {
            const start = performance.now();
            const observer = new MutationObserver(() => {
              if (location.href !== target) return;
              observer.disconnect();
              window.__navMeasure = {dom_commit_ms: performance.now() - start};
              requestAnimationFrame(() => {
                window.__navMeasure.first_frame_ready_ms = performance.now() - start;
              });
            });
            observer.observe(document.documentElement, {subtree:true, childList:true, attributes:true});
          }, {capture:true, once:true});
        }""", origin + dest)
        before_r = len(requests)
        intent_requests = before_r - intent_before_r
        start = time.monotonic()
        if mode == "touch":
            link.tap(timeout=5000)
        elif mode == "keyboard":
            link.press("Enter", timeout=5000)
        else:
            link.click(timeout=5000)
        page.wait_for_url(origin + dest, timeout=20000)
        ready(page, selector)
        elapsed = (time.monotonic() - start) * 1000
        nav_requests, nav_bytes = len(requests) - before_r, phase_bytes(requests[before_r:], transfers)
        intent_bytes = phase_bytes(requests[intent_before_r:before_r], transfers)
        intent_urls = phase_urls(requests[intent_before_r:before_r])
        tap_urls = phase_urls(requests[before_r:])
        same_document = page.evaluate("() => window.__navMeasure || {}")
        start = time.monotonic()
        page.go_back(wait_until="commit", timeout=20000)
        page.wait_for_url(origin + source, timeout=20000)
        ready(page, "body")
        back = (time.monotonic() - start) * 1000
        persisted_back = measure_state(page)["bfcache"]
        start = time.monotonic()
        page.go_forward(wait_until="commit", timeout=20000)
        page.wait_for_url(origin + dest, timeout=20000)
        ready(page, selector)
        forward = (time.monotonic() - start) * 1000
        page.go_back(wait_until="commit", timeout=20000)
        page.wait_for_url(origin + source, timeout=20000)
        ready(page, "body")
        warm_link = target_link(page, origin, dest, mode)
        warm_link.scroll_into_view_if_needed(timeout=5000)
        warm_r = len(requests)
        page.evaluate("""(target) => {
          window.__navMeasure = null;
          document.addEventListener('click', () => {
            const start = performance.now();
            const observer = new MutationObserver(() => {
              if (location.href !== target) return;
              observer.disconnect();
              window.__navMeasure = {warm_dom_commit_ms: performance.now() - start};
              requestAnimationFrame(() => {
                window.__navMeasure.warm_first_frame_ready_ms = performance.now() - start;
              });
            });
            observer.observe(document.documentElement, {subtree:true, childList:true, attributes:true});
          }, {capture:true, once:true});
        }""", origin + dest)
        start = time.monotonic()
        if mode == "touch":
            warm_link.tap(timeout=5000)
        elif mode == "keyboard":
            warm_link.press("Enter", timeout=5000)
        else:
            warm_link.click(timeout=5000)
        page.wait_for_url(origin + dest, timeout=20000)
        ready(page, selector)
        warm = (time.monotonic() - start) * 1000
        same_document.update(page.evaluate("() => window.__navMeasure || {}"))
        return {**same_document, "ready_ms": round(elapsed, 1), "back_ms": round(back, 1),
                "forward_ms": round(forward, 1), "warm_ready_ms": round(warm, 1),
                "warm_requests": len(requests) - warm_r, "warm_bytes": phase_bytes(requests[warm_r:], transfers),
                "warm_urls": phase_urls(requests[warm_r:]), "requests": nav_requests,
                "encoded_bytes": nav_bytes, "intent_requests": intent_requests,
                "intent_encoded_bytes": intent_bytes,
                "intent_plus_tap_bytes": intent_bytes + nav_bytes, "intent_urls": intent_urls, "tap_urls": tap_urls,
                "bfcache_back": persisted_back,
                "bfcache_forward": measure_state(page)["bfcache"], "page_errors": errors}
    finally:
        context.close()

def summary(samples):
    good = [x for x in samples if "error" not in x]
    keys = ("ready_ms", "dom_commit_ms", "first_frame_ready_ms", "back_ms", "forward_ms", "warm_ready_ms",
            "warm_dom_commit_ms", "warm_first_frame_ready_ms", "warm_requests", "warm_bytes", "ttfb", "fcp", "lcp", "cls", "load_ms", "requests", "encoded_bytes", "requests_at_load", "encoded_bytes_at_load",
            "intent_requests", "intent_encoded_bytes", "intent_plus_tap_bytes")
    result = {"successful": len(good), "attempted": len(samples)}
    for key in keys:
        values = sorted(x[key] for x in good if isinstance(x.get(key), (int, float)))
        if values:
            result[key] = {"median": round(statistics.median(values), 2),
                           "p95_nearest_rank": values[math.ceil(.95 * len(values)) - 1],
                           "min": values[0], "max": values[-1]}
    return result

def record(browser, count, callback):
    samples = []
    for _ in range(count):
        try:
            sample = callback(browser)
            if sample.get("page_errors"):
                sample["error"] = "Page JavaScript errors; see page_errors"
            samples.append(sample)
        except Exception as err:
            failure = str(err)[:500]
            print("Measurement failed:", failure, flush=True)
            samples.append({"error": failure})
    return {"samples": samples, "summary": summary(samples)}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("navigation-report.json"))
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("runs must be positive")
    report = {"method": "Fresh context for each cold and click run; 150ms pointer/keyboard intent; touch no hover; real hosted network; click to visible target plus two animation frames includes browser automation overhead; same-document click capture to first DOM mutation and first animation-frame readiness when observable; nearest-rank p95 from finite sample, not field INP; CDP encoded network bytes for request IDs initiated in each phase and finished by measurement time (redirect final transfer only), full cold load and pointer intent separately; public request paths without query strings; excludes later work; Playwright default bfcache disable removed; blocked audio/video media endpoints; no network throttling.",
              "runner": platform.platform(), "runs_per_case": args.runs, "cases": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(ignore_default_args=["--disable-back-forward-cache"])
        report["chromium"] = browser.version
        for origin, path, selector in COLD_ROUTES:
            case = {"origin": origin, "route": path, "mode": "cold",
                    **record(browser, args.runs, lambda b: cold(b, origin, path, selector))}
            report["cases"].append(case)
            args.output.write_text(json.dumps(report, indent=2) + "\n")
            print(origin + path, "cold", case["summary"], flush=True)
        for origin, source, dest, selector in CLICK_ROUTES:
            for mode in ("pointer", "touch", "keyboard"):
                case = {"origin": origin, "source": source, "route": dest, "mode": mode,
                        **record(browser, args.runs, lambda b: click(b, origin, source, dest, selector, mode))}
                report["cases"].append(case)
                args.output.write_text(json.dumps(report, indent=2) + "\n")
                print(origin + source, "→", dest, mode, case["summary"], flush=True)
            args.output.write_text(json.dumps(report, indent=2) + "\n")
        browser.close()
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    # The artifact is still published when failed cases exist. Never silently
    # present missing measurements as successes.
    failed = sum(c["summary"]["successful"] < c["summary"]["attempted"] for c in report["cases"])
    print(f"{failed} cases contained failures; inspect raw samples.")
    return int(failed > 0)

if __name__ == "__main__":
    raise SystemExit(main())
