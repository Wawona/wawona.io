#!/usr/bin/env python3
"""Verify six-stage atlas via actual static Zola pages and three browser engines."""
import argparse
import gzip
import json
import mimetypes
import statistics
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--built-dir", type=Path, required=True)
parser.add_argument("--before", type=Path)
parser.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
parser.add_argument("--browser")
parser.add_argument("--screenshots", type=Path)
args = parser.parse_args()
root = args.built_dir.resolve()
data = json.loads((root / "data/platform-support-v1.json").read_text())
stages = data["north_star_stages"]["stages"]
assert len(stages) == 6
mapped = [g for s in stages for g in s["gates"]]
assert len(mapped) == len(set(mapped)) == len(data["north_star"]["policy"]["gates"])
assert set(mapped) == set(data["north_star"]["policy"]["gates"])
for stage in stages:
    records = [r for claims in data["north_star"]["claims"].values()
               for gate in stage["gates"] for r in claims.get(gate, [])]
    assert stage["records"] == len(records)
    assert stage["verified_records"] == sum(r["status"] == "verified" for r in records)
    assert stage["unavailable_records"] == sum(r["status"] == "unavailable" for r in records)

def serve(page, build, requests=None):
    def route(req):
        u = urlparse(req.request.url)
        if u.hostname != "wawona.io":
            return req.abort()
        f = build / u.path.lstrip("/")
        if f.is_dir():
            f /= "index.html"
        if f.is_file():
            if requests is not None:
                requests.add(f)
            return req.fulfill(path=str(f), content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
        return req.fulfill(status=404, body="not found")
    page.route("**/*", route)

def measure(browser, build, runs=5):
    stats = []
    for _ in range(runs):
        ctx = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = ctx.new_page()
        requests = set()
        serve(page, build, requests)
        page.add_init_script("""window.stageCls=0; try { new PerformanceObserver(l=>{
            for(const e of l.getEntries()) if(!e.hadRecentInput) window.stageCls+=e.value
        }).observe({type:'layout-shift',buffered:true}) } catch {}""")
        page.goto("https://wawona.io/docs/", wait_until="domcontentloaded")
        page.locator('.docs-intro a[href="/compatibility/"]').wait_for()
        page.wait_for_timeout(200)
        requests.clear()
        elapsed = page.evaluate("""async () => {
            const begin=performance.now(); document.querySelector('.docs-intro a[href="/compatibility/"]').click();
            for(let i=0;i<300;i++) {
                if(document.querySelector('#support-map-title')) {
                    await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                    return performance.now()-begin;
                }
                await new Promise(r=>requestAnimationFrame(r));
            }
            return -1;
        }""")
        assert elapsed >= 0
        page.wait_for_timeout(250)
        stats.append({"route_ms": elapsed, "cls": page.evaluate("window.stageCls"),
                      "unique_route_bytes": sum(f.stat().st_size for f in requests if f.is_file())})
        ctx.close()
    return {"runs": stats, "route_median_ms": statistics.median(x["route_ms"] for x in stats),
            "cls_max": max(x["cls"] for x in stats),
            "route_median_unique_bytes": statistics.median(x["unique_route_bytes"] for x in stats)}

with sync_playwright() as p:
    browser = getattr(p, args.engine).launch(executable_path=args.browser,
         args=["--no-sandbox", "--disable-dev-shm-usage"] if args.engine == "chromium" else [])
    for width in (320, 390, 768, 1440):
        context = browser.new_context(viewport={"width": width, "height": 900},
                                      color_scheme="dark" if width in (390, 1440) else "light",
                                      permissions=["clipboard-read", "clipboard-write"] if args.engine == "chromium" else [])
        page = context.new_page()
        serve(page, root)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("https://wawona.io/docs/", wait_until="domcontentloaded")
        page.locator('.docs-intro a[href="/compatibility/"]').click()
        page.wait_for_url("https://wawona.io/compatibility/")
        page.locator(".support-stage").first.wait_for()
        assert page.locator(".support-stage").count() == 6
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        assert page.locator(".support-stage[open]").count() == 0
        chart = page.locator(".support-completion")
        assert chart.locator("circle").count() == 2 * len(stages)
        assert chart.locator("li").count() == len(stages)
        assert f"{len(stages)}/{len(stages)}" in chart.inner_text()
        assert all(chart.locator(f'a[href="#stage-{stage["id"]}"]').count() == 1 for stage in stages)
        assert chart.evaluate("""el => {
            const rings = [...el.querySelectorAll('svg')].map(x => x.getBoundingClientRect());
            return rings.every(r => r.width > 80 && Math.abs(r.width-r.height) <= 1) &&
                   new Set([...el.querySelectorAll('.is-goal circle')].map(x => getComputedStyle(x).stroke)).size === 6;
        }""")
        if args.screenshots and width in (390, 1440):
            args.screenshots.mkdir(parents=True, exist_ok=True)
            chart.screenshot(path=args.screenshots / f"completion-{args.engine}-{width}.png")
        if args.screenshots and width in (390, 1440):
            args.screenshots.mkdir(parents=True, exist_ok=True)
            page.locator(".support-stage-section").scroll_into_view_if_needed()
            page.screenshot(path=args.screenshots / f"stage-overview-{args.engine}-{width}.png")
        first = page.locator("#stage-convergence")
        first.locator("summary").focus()
        page.keyboard.press("Enter")
        assert first.get_attribute("open") is not None
        assert page.url.endswith("#stage-convergence")
        assert first.locator("a[href='#north-gate-contract']").count() == 1
        if width == 1440:
            assert first.bounding_box()["width"] >= page.locator(".support-stage-grid").bounding_box()["width"] - 2
        if args.screenshots and width in (390, 1440):
            page.locator("#stage-convergence").scroll_into_view_if_needed()
            page.screenshot(path=args.screenshots / f"stage-expanded-{args.engine}-{width}.png")
        if args.engine == "chromium":
            first.locator("[data-stage-copy='text']").click()
            page.wait_for_function("document.querySelector('#stage-convergence [data-stage-status]').textContent === 'Task copied.'")
            assert "Wawona engineering stage: Convergence" in page.evaluate("navigator.clipboard.readText()")
            first.locator("[data-stage-copy='json']").click()
            page.wait_for_function("document.querySelector('#stage-convergence textarea').value.startsWith('{')")
            page.wait_for_function("""async () => { try { return JSON.parse(await navigator.clipboard.readText()).stage === "convergence" } catch { return false } }""")
        # Force clipboard failure on each engine; fallback exposes complete selectable text/JSON.
        page.evaluate("""Object.defineProperty(navigator.clipboard, 'writeText', {
            value:()=>Promise.reject(new Error('fixture denied')), configurable:true})""")
        first.locator("[data-stage-copy='text']").click()
        first.locator("[data-stage-payload]").wait_for(state="visible")
        value = first.locator("[data-stage-payload]").input_value()
        assert "North Star:" in value and "Next task:" in value and "0 scoped records" in value             if stages[0]["records"] == 0 else "Formal ledger:" in value
        first.locator("[data-stage-copy='json']").click()
        page.wait_for_function("""() => {
            try { return JSON.parse(document.querySelector('#stage-convergence textarea').value).stage === 'convergence' }
            catch { return false }
        }""")
        task = json.loads(first.locator("[data-stage-payload]").input_value())
        assert task["policy_commit"] == data["north_star"]["commit"]
        assert [g["gate"] for g in task["gates"]] == stages[0]["gates"]
        assert task["proof"]["records"] == stages[0]["records"]
        assert "release claim" in task["note"]
        if args.screenshots and width in (390, 1440):
            page.locator("#stage-convergence").scroll_into_view_if_needed()
            page.screenshot(path=args.screenshots / f"stage-copy-fallback-{args.engine}-{width}.png")
        second = page.locator("#stage-real-wayland")
        second.locator("summary").click()
        assert page.url.endswith("#stage-real-wayland")
        page.go_back()
        page.wait_for_url("**/#stage-convergence")
        assert first.get_attribute("open") is not None
        page.go_forward()
        page.wait_for_url("**/#stage-real-wayland")
        assert second.get_attribute("open") is not None
        page.goto("https://wawona.io/compatibility/#stage-release-train", wait_until="domcontentloaded")
        page.locator("#stage-release-train[open]").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        assert page.locator("#stage-release-train").inner_text().find("Unified release") >= 0
        assert not errors, errors
        context.close()
    for width in (320, 390, 768, 1440):
        for theme in ("light", "dark"):
            context = browser.new_context(viewport={"width": width, "height": 900},
                                          color_scheme=theme, reduced_motion="reduce",
                                          java_script_enabled=False)
            page = context.new_page()
            serve(page, root)
            page.goto("https://wawona.io/compatibility/", wait_until="domcontentloaded")
            chart = page.locator(".support-completion")
            assert chart.is_visible()
            assert chart.locator("circle").count() == 2 * len(stages)
            assert chart.locator("li").count() == len(stages)
            text = chart.inner_text()
            assert f"{len(stages)}/{len(stages)}" in text
            assert f"{len(data['north_star']['release_targets'])} accepted release profiles." in text
            if not data["north_star"]["claims"] and not data["north_star"]["release_targets"]:
                assert f"0/{len(stages)}" in text
            else:
                assert "Not measured" in text
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            if args.screenshots and width in (390, 1440):
                chart.screenshot(path=args.screenshots / f"completion-{args.engine}-{width}-{theme}-nojs.png")
            context.close()
    print(f"{args.engine}: six stages, ledger partition, keyboard, deep links, history, plain/JSON copy fallback, four widths and eight JS-disabled completion states pass")
    if args.before and args.engine == "chromium":
        before = args.before.resolve()
        receipt = {"baseline": measure(browser, before), "candidate": measure(browser, root)}
        for key, build in (("baseline", before), ("candidate", root)):
            receipt[key]["atlas_html_gzip_bytes"] = len(gzip.compress((build/"compatibility/index.html").read_bytes(), mtime=0))
            receipt[key]["agent_json_gzip_bytes"] = len(gzip.compress((build/"data/platform-support-v1.json").read_bytes(), mtime=0))
        print(json.dumps(receipt, indent=2))
        if args.screenshots:
            (args.screenshots/"stage-benchmark.json").write_text(json.dumps(receipt, indent=2)+"\n")
    browser.close()
