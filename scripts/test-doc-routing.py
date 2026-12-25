#!/usr/bin/env python3
"""Validate actual route activation, fallback, history and release boundaries."""
import argparse
import asyncio
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.async_api import async_playwright

ORIGIN = "https://wawona.io"
SOURCE = "/docs/user/graphics/"
NEXT = "/docs/user/android/"
PREV = "/docs/user/desktop/"
KEYS = ["description", "og:title", "og:description", "og:url", "og:type",
        "twitter:title", "twitter:description", "twitter:card"]


class Fixture:
    def __init__(self, build):
        self.build = build
        self.requests = []
        self.mode = ""

    async def serve(self, route):
        url = urlsplit(route.request.url)
        if url.netloc != "wawona.io":
            return await route.abort()
        path = (self.build / unquote(url.path).lstrip("/")).resolve()
        if not path.is_relative_to(self.build):
            return await route.abort()
        if path.is_dir():
            path /= "index.html"
        if not path.is_file():
            return await route.fulfill(status=404)
        data = path.read_bytes()
        if self.mode == "delay-font" and route.request.resource_type == "font":
            await asyncio.sleep(.5)
        self.requests.append((url.path, route.request.resource_type, url.query))
        if route.request.resource_type == "fetch" and url.path == NEXT + "route-v1.json":
            if self.mode == "missing":
                return await route.fulfill(status=404)
            if self.mode == "malformed":
                return await route.fulfill(body="{", content_type="application/json")
            if self.mode == "wrong-route":
                payload = json.loads(data)
                payload["path"] = PREV
                payload["title"] = "wrong fragment, never display"
                data = json.dumps(payload).encode()
            if self.mode in ("stale", "new-release"):
                payload = json.loads(data)
                payload["release"] = "0" * 64
                payload["title"] = "stale fragment, never display"
                data = json.dumps(payload).encode()
            if self.mode == "race":
                await asyncio.sleep(.5)
        if self.mode == "race" and url.path == PREV + "route-v1.json":
            await asyncio.sleep(.02)
        if self.mode == "new-release" and url.path == NEXT:
            release = json.loads((self.build / NEXT.lstrip("/") / "route-v1.json").read_text())["release"]
            data = data.replace(release.encode(), b"0" * 64)
        await route.fulfill(body=data, content_type=mimetypes.guess_type(path)[0]
                            or "application/octet-stream")

    def count(self, path, kind=None):
        return sum(u == path and (kind is None or r == kind) for u, r, _ in self.requests)


async def make_context(browser, fixture, engine, mobile=False, light=False, save=False, js=True):
    ctx = await browser.new_context(viewport={"width":390 if mobile else 1440,"height":844},
                                    has_touch=mobile, is_mobile=mobile and engine!="firefox",
                                    device_scale_factor=3 if mobile else 1,
                                    color_scheme="light" if light else "dark",
                                    reduced_motion="reduce", java_script_enabled=js)
    await ctx.route("**/*",fixture.serve)
    if save:
        await ctx.add_init_script("""Object.defineProperty(navigator, 'connection', {
            value: {saveData:true, effectiveType:'2g'}, configurable:true
        })""")
    return ctx


async def assert_target(page, build, path):
    await page.wait_for_url(ORIGIN + path)
    route = json.loads((build / path.lstrip("/") / "route-v1.json").read_text())
    assert route["path"] == path
    assert await page.title() == route["title"], (await page.title(), route["title"])
    for key in KEYS:
        selector = f'meta[{"property" if key.startswith("og:") else "name"}="{key}"]'
        node = page.locator(selector)
        if key in route["meta"]:
            assert await node.get_attribute("content") == route["meta"][key], key
        else:
            assert await node.count() == 0, key
    assert await page.locator(".docs-shell .docs-page-head .page-header").count() == 1
    assert await page.locator(".docs-sidebar li.current a").get_attribute("href") == ORIGIN+path
    assert await page.locator("#spa-main").get_attribute("aria-busy") is None
    assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")


async def run(browser, args):
    # Real next/back/forward and prefetch budgets under both input types/themes.
    for mobile, light in ((False,False),(False,True),(True,False),(True,True)):
        f=Fixture(args.build)
        ctx=await make_context(browser,f,args.engine,mobile,light)
        page=await ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        await page.goto(ORIGIN+SOURCE,wait_until="load")
        await page.wait_for_timeout(1700)
        assert_target_count=f.count(NEXT+"route-v1.json")
        assert assert_target_count==1, f.requests
        speculative=[u for u,r,q in f.requests if u.endswith("route-v1.json")]
        assert set(speculative).issubset({NEXT+"route-v1.json",PREV+"route-v1.json"}), speculative
        release=await page.locator('meta[name="wawona-docs-release"]').get_attribute("content")
        assert all(q=="release="+release for u,r,q in f.requests if u.endswith("route-v1.json"))
        await page.evaluate("window.scrollTo(0, 350)")
        await page.wait_for_timeout(90)
        await page.evaluate("""() => {
            window.docSentinel='same-document';
            document.addEventListener('click', () => window.leaveScroll=window.scrollY,
                                      {capture:true,once:true});
        }""")
        link=page.locator(".docs-prevnext-next")
        if mobile:
            await link.tap()
        else:
            await link.focus()
            await link.press("Enter")
        await assert_target(page,args.build,NEXT)
        assert f.count(NEXT+"route-v1.json")==1
        assert f.count(NEXT)==0
        assert await page.evaluate("window.docSentinel")=="same-document"
        previous=await page.evaluate("window.leaveScroll")
        await page.wait_for_timeout(90)
        assert abs(await page.evaluate("window.scrollY"))<=2
        await page.go_back()
        await assert_target(page,args.build,SOURCE)
        await page.wait_for_timeout(150)
        restored=await page.evaluate("window.scrollY")
        assert abs(restored-previous)<=3, (previous,restored)
        await page.go_forward()
        await assert_target(page,args.build,NEXT)
        if args.screenshots:
            await page.screenshot(path=args.screenshots/f'{args.engine}-{"phone" if mobile else "desktop"}-{"light" if light else "dark"}.png')
        assert not errors, errors
        await ctx.close()
    print(args.engine,"keyboard, touch, release, metadata, history and responsive widths: PASS")

    # Missing, malformed and wrong-release JSON must read canonical HTML.
    for mode in ("missing","malformed","wrong-route","stale","new-release"):
        f=Fixture(args.build);f.mode=mode
        ctx=await make_context(browser,f,args.engine,save=True)
        page=await ctx.new_page()
        await page.goto(ORIGIN+SOURCE,wait_until="load")
        await page.wait_for_timeout(700)
        assert not any(u.endswith("route-v1.json") for u,r,q in f.requests), f.requests
        await page.evaluate("window.docSentinel='same-document'")
        await page.locator(".docs-prevnext-next").click()
        await assert_target(page,args.build,NEXT)
        assert f.count(NEXT+"route-v1.json")==1
        assert f.count(NEXT,"fetch")==1
        if mode=="new-release":
            await page.wait_for_load_state("load")
            assert await page.evaluate("window.docSentinel===undefined")
        else:
            assert await page.evaluate("window.docSentinel")=="same-document"
        await ctx.close()
    print(args.engine,"save-data, malformed/absent/stale fragment, hard reload across release: PASS")

    # Latest actual user click wins while the earlier request is in flight.
    f=Fixture(args.build);f.mode="race"
    ctx=await make_context(browser,f,args.engine,save=True)
    page=await ctx.new_page()
    await page.goto(ORIGIN+SOURCE,wait_until="load")
    await page.locator(".docs-prevnext-next").click()
    await page.locator(".docs-prevnext-prev").click()
    await assert_target(page,args.build,PREV)
    await page.wait_for_timeout(650)
    await assert_target(page,args.build,PREV)
    assert f.count(NEXT+"route-v1.json")==1 and f.count(PREV+"route-v1.json")==1
    await ctx.close()
    print(args.engine,"out-of-order requests: PASS")

    # The canonical link remains accessible without scripts.
    f=Fixture(args.build)
    ctx=await make_context(browser,f,args.engine,js=False)
    page=await ctx.new_page()
    await page.goto(ORIGIN+SOURCE)
    await page.locator(".docs-prevnext-next").click()
    await assert_target(page,args.build,NEXT)
    assert f.count(NEXT,"document")==1
    assert not any(u.endswith("route-v1.json") for u,r,q in f.requests)
    await ctx.close()
    print(args.engine,"native no-script route: PASS")

    # Direct docs anchors and search highlight survive the router.
    f=Fixture(args.build)
    ctx=await make_context(browser,f,args.engine,save=True)
    page=await ctx.new_page()
    await page.goto(ORIGIN+"/docs/contributor/protocols/?h=wayland",wait_until="load")
    assert await page.locator("#spa-main mark").count()>0
    assert "h=" not in page.url
    link=page.locator(".docs-toc-rail .toc a").first
    anchor=await link.get_attribute("href")
    await link.click()
    await page.wait_for_timeout(250)
    assert page.url.endswith(anchor)
    assert await page.evaluate("""() => {
      const el=document.getElementById(decodeURIComponent(location.hash.slice(1)));
      return !!el && el.getBoundingClientRect().top >=
        document.querySelector('.site-top').getBoundingClientRect().bottom - 2;
    }"""), page.url
    await ctx.close()
    print(args.engine,"search highlight and sticky hash target: PASS")


    # Persistent site chrome must still respond to real resizing, font loading,
    # theme changes and menu closure. Measure calls after a settled initial load.
    for light in (False, True):
        f=Fixture(args.build); f.mode="delay-font"
        ctx=await make_context(browser,f,args.engine,light=light)
        page=await ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        await page.goto(ORIGIN+SOURCE,wait_until="domcontentloaded")
        await page.evaluate("document.fonts.ready")
        await page.wait_for_timeout(150)
        menu=page.locator(".mobile-menu-btn")
        docs=page.locator(".docs-nav-menu-btn")
        await page.evaluate("""() => {
          window.navSyncs=0;
          const sync=window.syncNavCollapse;
          window.syncNavCollapse=()=>{window.navSyncs++;sync();};
        }""")
        assert not await menu.is_visible()
        for width in (320,390,768,1440):
            await page.set_viewport_size({"width":width,"height":844})
            await page.wait_for_function("innerWidth=="+str(width))
            await page.wait_for_timeout(150)
            assert await menu.is_visible() == (width<=768), width
            assert await docs.is_visible() == (width<=768), width
            await page.evaluate("window.navSyncs=0")
            if width<=768:
                # Real docs menu link must close its own panel, without measuring
                # the unchanged global menu or re-opening either disclosure.
                await docs.click()
                assert await docs.get_attribute("aria-expanded")=="true"
                dest=SOURCE if page.url==ORIGIN+NEXT else NEXT
                await page.locator(f'.docs-nav-links a[href="{ORIGIN+dest}"]').click()
            else:
                dest=NEXT if page.url==ORIGIN+SOURCE else PREV
                link=page.locator(".docs-prevnext-next" if dest==NEXT else ".docs-prevnext-prev")
                dest=urlsplit(await link.get_attribute("href")).path
                await link.click()
            await assert_target(page,args.build,dest)
            await page.wait_for_timeout(500)
            assert await page.evaluate("window.navSyncs")==0, (width,dest)
            assert await docs.get_attribute("aria-expanded")=="false"
            assert await menu.get_attribute("aria-expanded")=="false"
            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
        # Theme changes do not alter navigation width; shrinking still collapses
        # the chrome and opening the global panel still permits navigation.
        await page.locator("#dark-mode-toggle").click()
        await page.wait_for_timeout(1000)
        assert not await menu.is_visible()
        await page.set_viewport_size({"width":390,"height":844})
        await menu.wait_for(state="visible")
        await menu.click()
        assert await menu.get_attribute("aria-expanded")=="true"
        await page.locator('.site-nav .right-nav a[href="/faq/"]').click()
        await page.wait_for_url(ORIGIN+"/faq/")
        await page.wait_for_timeout(600)
        assert await menu.get_attribute("aria-expanded")=="false"
        assert not await page.locator(".site-nav .right-nav").evaluate("e=>e.classList.contains('active')")
        assert not await page.locator("html").evaluate("e=>e.classList.contains('nav-menu-open')")
        await page.go_back()
        await assert_target(page,args.build,dest)
        await page.set_viewport_size({"width":1440,"height":844})
        await menu.wait_for(state="hidden")
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
        assert not errors, errors
        await ctx.close()
    print(args.engine,"unchanged docs chrome, resize, delayed fonts, theme, both menus: PASS")


async def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build",type=Path)
    ap.add_argument("--engine",choices=["chromium","firefox","webkit"],default="chromium")
    ap.add_argument("--browser")
    ap.add_argument("--screenshots",type=Path)
    args=ap.parse_args()
    args.build=args.build.resolve()
    if args.screenshots: args.screenshots.mkdir(parents=True,exist_ok=True)
    async with async_playwright() as pw:
        browser=await getattr(pw,args.engine).launch(executable_path=args.browser)
        try: await run(browser,args)
        finally: await browser.close()


if __name__=="__main__":
    asyncio.run(main())
