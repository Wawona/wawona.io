#!/usr/bin/env python3
"""Matched offline browser rendering/route timings (not field or live network).

A and B alternate on identical browser, profile and simulated HTML/JSON RTT.
Actual click/tap/keyboard events; fresh context per trial, no HTTP cache.
"""
import argparse
import asyncio
import gzip
import json
import math
import mimetypes
import statistics
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.async_api import async_playwright

ORIGIN = "https://wawona.io"
INIT = """() => {
    window.__docMetrics={cls:0};
    try { new PerformanceObserver(l => {
      for(const e of l.getEntries()) if(!e.hadRecentInput) window.__docMetrics.cls += e.value
    }).observe({type:'layout-shift',buffered:true}); } catch {}
}"""
MEASURE = """target => {
  window.__docNavigation = null;
  document.addEventListener('click', () => {
    const start = performance.now();
    const spa = document.getElementById('spa-main');
    const observer = new MutationObserver(() => {
      if(location.href !== target) return;
      observer.disconnect();
      window.__docNavigation = {commit: performance.now()-start};
      requestAnimationFrame(() => {
        window.__docNavigation.frame = performance.now()-start;
        requestAnimationFrame(() => window.__docNavigation.after_frame = performance.now()-start);
      });
    });
    observer.observe(spa,{subtree:true,childList:true});
  }, {capture:true,once:true});
}"""


async def sample(browser, engine, build, source, mode, rtt):
    mobile = mode == "touch"
    context = await browser.new_context(
        viewport={"width":390 if mobile else 1440,"height":844},
        is_mobile=mobile and engine != "firefox", has_touch=mobile,
        device_scale_factor=3 if mobile else 1,
        color_scheme="dark", reduced_motion="no-preference")
    requests, errors = [], []
    async def serve(route):
        url = urlsplit(route.request.url)
        if url.netloc != "wawona.io":
            return await route.abort()
        file = (build / unquote(url.path).lstrip("/")).resolve()
        if not file.is_relative_to(build):
            return await route.abort()
        if file.is_dir():
            file /= "index.html"
        if not file.is_file():
            return await route.fulfill(status=404)
        data = file.read_bytes()
        if file.suffix in (".html", ".json"):
            if url.path.startswith("/docs/"):
                requests.append({"path":url.path, "bytes":len(data),
                                 "gzip":len(gzip.compress(data))})
                if route.request.resource_type == "fetch":
                    await asyncio.sleep(rtt/1000)
        await route.fulfill(body=data, content_type=mimetypes.guess_type(file)[0]
                            or "application/octet-stream")
    await context.route("**/*", serve)
    await context.add_init_script("(" + INIT + ")()")
    page = await context.new_page()
    page.on("pageerror",lambda e: errors.append(str(e)))
    try:
        await page.goto(ORIGIN + source,wait_until="domcontentloaded")
        await page.wait_for_timeout(800)
        before = len(requests)
        link = page.locator(".docs-prevnext-next")
        target = await link.get_attribute("href")
        assert target and target.startswith(ORIGIN)
        cold_cls = await page.evaluate("window.__docMetrics?.cls")
        async def activate(link, warm=False):
            if mode=="pointer":
                await link.hover()
                await page.wait_for_timeout(150)
            elif mode=="keyboard":
                await link.focus()
                await page.wait_for_timeout(150)
            if mode=="touch":
                await page.evaluate(MEASURE,target)
                await link.tap()
            elif mode=="keyboard":
                await page.evaluate(MEASURE,target)
                await link.press("Enter")
            else:
                await page.evaluate(MEASURE,target)
                await link.click()
            await page.wait_for_url(target)
            await page.wait_for_function("window.__docNavigation?.after_frame != null")
            result = await page.evaluate("window.__docNavigation")
            assert await page.locator(".docs-shell .docs-page-head .page-header").count() == 1
            return result
        actual = await activate(link)
        after = len(requests)
        assert await page.evaluate("window.scrollY") < 3
        await page.go_back()
        await page.wait_for_url(ORIGIN + source)
        await page.wait_for_selector(".docs-prevnext-next")
        await page.go_forward()
        await page.wait_for_url(target)
        await page.wait_for_selector(".docs-shell")
        await page.go_back()
        await page.wait_for_url(ORIGIN+source)
        await page.wait_for_selector(".docs-prevnext-next")
        warm_start=len(requests)
        warm=await activate(page.locator(".docs-prevnext-next"),True)
        warm_end=len(requests)
        assert not errors, errors
        return {"commit":actual["commit"],"frame":actual["frame"],
                "after_frame":actual["after_frame"], "warm_commit":warm["commit"],
                "warm_frame":warm["frame"],"warm_after_frame":warm["after_frame"],
                "cold_cls":cold_cls, "speculation":requests[1:before],
                "activation":requests[before:after], "warm":requests[warm_start:warm_end]}
    finally:
        await context.close()


def stats(rows):
    values = {}
    for k in ["commit","frame","after_frame","warm_commit","warm_frame","warm_after_frame","cold_cls"]:
        a = sorted(r[k] for r in rows)
        values[k]={"median":round(statistics.median(a),2),
                   "p95":round(a[math.ceil(.95*len(a))-1],2)}
    for k in ["speculation","activation","warm"]:
        values[k+"_bytes"] = statistics.median(sum(x["bytes"] for x in r[k]) for r in rows)
        values[k+"_requests"] = statistics.median(len(r[k]) for r in rows)
        values[k+"_gzip_estimate"]=statistics.median(sum(x["gzip"] for x in r[k]) for r in rows)
    return values


async def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--before",type=Path,required=True)
    ap.add_argument("--after",type=Path,required=True)
    ap.add_argument("--engine",choices=["chromium","firefox","webkit"],default="chromium")
    ap.add_argument("--browser")
    ap.add_argument("--runs",type=int,default=5)
    ap.add_argument("--rtt-ms",type=int,default=100)
    ap.add_argument("--output",type=Path,default=Path("doc-routing.json"))
    args=ap.parse_args()
    async with async_playwright() as pw:
        browser=await getattr(pw,args.engine).launch(executable_path=args.browser)
        report={"browser":args.engine,"version":browser.version,"simulated_route_rtt_ms":args.rtt_ms,"cases":[]}
        try:
            for source in ("/docs/user/graphics/","/docs/contributor/porting/"):
                for mode in ("touch","pointer","keyboard"):
                    case={"source":source,"mode":mode,"before":[],"after":[]}
                    for i in range(args.runs):
                        for side in (("before","after") if i%2==0 else ("after","before")):
                            case[side].append(await sample(browser,args.engine,getattr(args,side).resolve(),source,mode,args.rtt_ms))
                    case["stats"]={side:stats(case[side]) for side in ("before","after")}
                    report["cases"].append(case)
                    args.output.write_text(json.dumps(report,indent=2)+"\n")
                    print(source,mode,json.dumps(case["stats"]),flush=True)
        finally:
            await browser.close()


if __name__=="__main__":
    asyncio.run(main())
