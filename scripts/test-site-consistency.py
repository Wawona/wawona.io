#!/usr/bin/env python3
"""Browser checks for homepage contrast, download controls and FAQ disclosures.

Run against a Zola build with Playwright. No network requests leave the local
build fixture; clipboard writes and survey interactions remain isolated.
"""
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
parser.add_argument("--baseline", action="store_true", help="Capture pre-fix measurements without requiring new styles")
args = parser.parse_args()
root = args.built_dir.resolve()

CONTRAST = """e => {
    const rgb = value => value.match(/[0-9.]+/g).slice(0,3).map(Number);
    const luminance = values => values.map(x => x/255)
      .map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4)
      .reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
    const style = getComputedStyle(e);
    let probe = document.createElement('span');
    probe.style.backgroundColor = 'var(--bg-0)';
    e.append(probe);
    const bg = luminance(rgb(style.backgroundColor === 'rgba(0, 0, 0, 0)' ? getComputedStyle(probe).backgroundColor : style.backgroundColor));
    probe.remove();
    const fg = luminance(rgb(style.color));
    return (Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
}"""
with sync_playwright() as p:
    engine = getattr(p, args.engine)
    browser = engine.launch(executable_path=args.browser, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"] if args.engine == "chromium" else [])
    for theme in ("light", "dark"):
        for width in (320, 390, 1440):
            ctx = browser.new_context(viewport={"width":width,"height":900}, color_scheme=theme,
                reduced_motion="reduce", permissions=["clipboard-read","clipboard-write"] if args.engine=="chromium" else [])
            page = ctx.new_page()

            def route(request):
                url = urlparse(request.request.url)
                if url.hostname != "wawona.io":
                    return request.abort()
                file = root / url.path.lstrip("/")
                if file.is_dir(): file /= "index.html"
                if file.is_file():
                    return request.fulfill(path=str(file),content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
                return request.fulfill(status=404,body="not found")

            def screenshot(locator, label):
                if args.screenshots and width in (390,1440):
                    args.screenshots.mkdir(parents=True,exist_ok=True)
                    locator.screenshot(path=args.screenshots/f"{args.engine}-{theme}-{width}-{label}.png")

            page.route("**/*",route)
            page.goto("https://wawona.io/",wait_until="domcontentloaded")
            hero = page.locator(".lp-hero-sub")
            contrast = hero.evaluate(CONTRAST)
            if not args.baseline: assert contrast >= 4.5, (theme,width,contrast)
            assert page.locator('.lp-hero-links a[href="/compatibility/"]').count()==1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            screenshot(page.locator(".lp-hero"),"homepage")

            page.goto("https://wawona.io/faq/",wait_until="domcontentloaded")
            first = page.locator(".faq-content details").first
            summary = first.locator("summary")
            share = first.locator(".faq-share")
            faq_height = summary.bounding_box()["height"]
            summary.hover()
            page.keyboard.press("Tab") # establish native keyboard modality
            summary.focus()
            if not args.baseline:
                assert summary.bounding_box()["height"] >= 44
                assert summary.evaluate("e=>getComputedStyle(e,'::after').content === '\"\"'")
                assert summary.evaluate("e=>getComputedStyle(e).outlineStyle === 'solid'")
                assert page.locator(".faq-content details > summary").evaluate_all("rows=>rows.every(r=>r.clientHeight>=44 && r.scrollWidth<=r.clientWidth+2)")
                assert share.evaluate("e=>getComputedStyle(e).position === 'static'")
                assert share.bounding_box()["width"] >= 44
                assert share.evaluate(CONTRAST) >= 4.5
                assert share.bounding_box()["x"]+share.bounding_box()["width"]+6 < summary.bounding_box()["x"]+summary.bounding_box()["width"]
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            screenshot(page.locator(".faq-content"),"faq")
            page.keyboard.press("Enter")
            assert first.get_attribute("open") is not None
            page.keyboard.press("Space")
            assert first.get_attribute("open") is None
            share.focus()
            if not args.baseline:
                page.wait_for_function("Number(getComputedStyle(document.querySelector('.faq-content details .faq-share')).opacity) > 0.95")
                assert share.evaluate("e=>getComputedStyle(e).outlineStyle === 'solid'")
            page.keyboard.press("Enter")
            ident=first.get_attribute("id")
            page.wait_for_url("https://wawona.io/faq/#"+ident)
            assert first.get_attribute("open") is not None
            if args.engine=="chromium":
                assert page.evaluate("navigator.clipboard.readText()")=="https://wawona.io/faq/#"+ident
            page.goto("https://wawona.io/faq/#"+ident,wait_until="domcontentloaded")
            assert page.locator("#"+ident).get_attribute("open") is not None

            page.goto("https://wawona.io/download/",wait_until="domcontentloaded")
            page.locator("#dl-survey-platform").select_option("Linux")
            page.locator("#download-survey-skip").click()
            modal=page.locator("#surveySkipModal")
            modal.wait_for(state="visible")
            secondary=modal.locator("#survey-skip-save")
            family=secondary.evaluate("e=>getComputedStyle(e).fontFamily")
            if not args.baseline: assert family==page.locator(".download-page").evaluate("e=>getComputedStyle(e).fontFamily")
            page.keyboard.press("Tab")
            secondary.focus()
            if not args.baseline: assert secondary.evaluate("e=>getComputedStyle(e).outlineStyle === 'solid'")
            screenshot(modal.locator(".feed-modal-content"),"download")
            page.keyboard.press("Escape")
            assert modal.is_hidden()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            print(args.engine,theme,width, f"contrast={contrast:.2f}, FAQ={faq_height:.1f}px, download font={family}",flush=True)
            ctx.close()
    browser.close()
