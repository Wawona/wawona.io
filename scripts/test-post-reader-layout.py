#!/usr/bin/env python3
"""Verify post reading geometry and contents links using a built Zola site."""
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
route = "/posts/introducing-wawona/"
with sync_playwright() as p:
    browser = getattr(p, args.engine).launch(executable_path=args.browser)
    for width in (320, 390, 768, 1024, 1440, 1780, 2048):
        for theme in ("light", "dark"):
            context = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=theme)
            page = context.new_page()
            def serve(r):
                url = urlparse(r.request.url)
                if url.hostname != "wawona.io":
                    return r.abort()
                f = root / url.path.lstrip("/")
                if f.is_dir():
                    f /= "index.html"
                if f.is_file():
                    return r.fulfill(path=str(f), content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
                r.fulfill(status=404, body="Not found")
            page.route("**/*", serve)
            page.goto("https://wawona.io" + route, wait_until="domcontentloaded")
            page.locator(".post-reader-toc").wait_for()
            page.evaluate("(theme) => {document.documentElement.classList.remove('light','dark'); document.documentElement.classList.add(theme)}", theme)
            page.evaluate("document.fonts.ready")
            g = page.evaluate("""() => {
                const r = s => {const {left,right,top,bottom,width}=document.querySelector(s).getBoundingClientRect();return {left,right,top,bottom,width}};
                return {nav:r('.site-top nav'), outer:r('.content'), title:r('.post-reader .title'), body:r('.post-reader > .body'), toc:r('.post-reader-toc'), viewport:document.documentElement.clientWidth, scroll:document.documentElement.scrollWidth, count:document.querySelectorAll('.toc').length, links:[...document.querySelectorAll('.post-reader-toc a')].every(a=>document.getElementById(decodeURIComponent(a.hash.slice(1))))};
            }""")
            assert abs(g["outer"]["left"]-g["nav"]["left"]) <= 2, (width, theme, g)
            assert abs(g["outer"]["right"]-g["nav"]["right"]) <= 2, (width, theme, g)
            assert abs(g["title"]["left"]-g["body"]["left"]) <= 2 and g["scroll"] <= g["viewport"]+1, (width, theme, g)
            assert g["count"] == 1 and g["links"], (width, theme, g)
            if width >= 880:
                assert g["body"]["right"] < g["toc"]["left"] and g["toc"]["right"] <= g["outer"]["right"]+1, (width, theme, g)
            else:
                assert g["toc"]["bottom"] <= g["body"]["top"]+1, (width, theme, g)
            if args.screenshots and width in (390, 1780):
                args.screenshots.mkdir(parents=True,exist_ok=True)
                page.screenshot(path=str(args.screenshots / f"{args.engine}-{theme}-{width}.png"))
            page.locator(".post-reader-toc a").first.click()
            page.wait_for_function("location.hash.length > 1")
            # A route swap must not reintroduce an external rail or lose the post shell.
            page.goto("https://wawona.io/posts/", wait_until="domcontentloaded")
            page.locator('a[href="/posts/introducing-wawona/"]').first.click()
            page.wait_for_url("https://wawona.io" + route)
            page.locator(".post-reader-toc").wait_for()
            assert page.locator(".toc").count() == 1
            print(args.engine, width, theme, "PASS", round(g["outer"]["left"]), round(g["body"]["width"]), round(g["toc"]["width"]), flush=True)
            context.close()
    browser.close()
