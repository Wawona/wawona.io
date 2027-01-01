#!/usr/bin/env python3
"""Verify the single active TOC heading in actual posts and docs."""
import argparse
import mimetypes
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--built-dir", type=Path, default=Path("public"))
parser.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
parser.add_argument("--browser")
parser.add_argument("--post", default="introducing-wawona")
args = parser.parse_args()
root = args.built_dir.resolve()
origin = "https://wawona.io"
post = f"/posts/{args.post}/"
doc = "/docs/contributor/protocols/"
with sync_playwright() as p:
    browser = getattr(p, args.engine).launch(executable_path=args.browser)
    for width in (390, 1780):
        context = browser.new_context(viewport={"width": width, "height": 900})
        page = context.new_page()
        page.set_default_timeout(8000)
        def serve(r):
            url = urlparse(r.request.url)
            if url.hostname != "wawona.io":
                return r.abort()
            f = root / url.path.lstrip("/")
            if f.is_dir():
                f /= "index.html"
            if f.is_file():
                return r.fulfill(path=str(f), content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
            return r.fulfill(status=404, body="not found")
        page.route("**/*", serve)
        for route in (post, doc):
            page.goto(origin + route, wait_until="domcontentloaded")
            toc = page.locator(".toc:visible")
            assert toc.count() == 1
            links = toc.locator("a")
            assert links.count() >= 2
            def assert_selected(href):
                selected = toc.locator("li.selected > a")
                assert selected.count() == 1, (route, width, selected.count())
                assert selected.get_attribute("href") == href, (route, width, href, selected.get_attribute("href"))
                assert toc.locator('a[aria-current="location"]').count() == 1
            # Explicit pointer navigation, including final heading where scroll clamps.
            for i in sorted(set((0, 1, min(3, links.count()-1), links.count()-1))):
                target = links.nth(i)
                href = target.get_attribute("href")
                # Center the actual click target clear of the sticky navbar.
                target.evaluate("el => el.scrollIntoView({block:'center', inline:'nearest'})")
                target.click()
                page.wait_for_function("h => location.hash===h", arg=href)
                page.wait_for_timeout(120)
                assert_selected(href)
            # Scrolling changes the active heading, without retaining old selections.
            page.wait_for_timeout(550)
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_function("window.scrollY <= 1")
            page.wait_for_timeout(120)
            assert_selected(links.first.get_attribute("href"))
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_function("window.scrollY >= document.documentElement.scrollHeight - innerHeight - 2")
            page.wait_for_timeout(120)
            assert_selected(links.last.get_attribute("href"))
            # Deep links and browser history restore the same selected heading.
            href = links.nth(1).get_attribute("href")
            page.goto(origin + route + href, wait_until="domcontentloaded")
            page.wait_for_timeout(200)
            assert_selected(href)
            print(args.engine, width, route, "PASS", flush=True)
        # Actual navigation from the Posts index uses the router; no stale handlers.
        page.goto(origin + "/posts/", wait_until="domcontentloaded")
        page.locator(f'a[href="{post}"]').first.click()
        page.wait_for_url(origin + post)
        page.locator(".toc:visible a[aria-current='location']").wait_for()
        assert page.locator(".toc:visible li.selected > a").count() == 1
        context.close()
    browser.close()
