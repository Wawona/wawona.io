#!/usr/bin/env python3
"""Verify actual reviewed gallery cards, image geometry, lazy zoom and detail metadata."""
import argparse
import hashlib
import json
import mimetypes
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright

ORIGIN = "https://wawona.io"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built-dir", type=Path, required=True)
    parser.add_argument("--engine", choices=("chromium","firefox","webkit"), required=True)
    parser.add_argument("--browser")
    parser.add_argument("--screenshots", type=Path, required=True)
    args=parser.parse_args()
    root=args.built_dir.resolve()
    data=json.loads((root/"data/gallery-archive-v1.json").read_text())
    entries=data["entries"]
    if not entries:
        print("No approved archive entries in this build; fixture suite covers import and rendering.")
        return
    assert len({e["id"] for e in entries})==len(entries)
    class Metadata(HTMLParser):
        def __init__(self):
            super().__init__(); self.meta = {}; self.alts = []
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "meta" and a.get("property"): self.meta[a["property"]] = a.get("content")
            if tag == "img": self.alts.append(a.get("alt"))
    for e in entries:
        asset=root/e["asset"]["path"].lstrip("/")
        assert hashlib.sha256(asset.read_bytes()).hexdigest()==e["asset"]["sha256"]
        detail=root/"gallery"/e["slug"]/"index.html"
        parser=Metadata();parser.feed(detail.read_text())
        assert parser.meta["og:image"]==ORIGIN+e["asset"]["path"]
        assert parser.meta["article:published_time"]==e["posted_at"]
        assert e["alt"] in parser.alts
    args.screenshots.mkdir(parents=True,exist_ok=True)
    observations=[]
    with sync_playwright() as pw:
        browser=getattr(pw,args.engine).launch(executable_path=args.browser)
        for width,theme in [(390,"dark"),(390,"light"),(1440,"dark"),(1440,"light")]:
            context=browser.new_context(viewport={"width":width,"height":900},device_scale_factor=3 if width==390 else 1,color_scheme=theme,reduced_motion="reduce",has_touch=width==390)
            requests=[]; errors=[]
            def serve(route):
                u=urlsplit(route.request.url)
                if u.netloc!="wawona.io":return route.abort()
                f=(root/unquote(u.path.lstrip("/"))).resolve()
                if not f.is_relative_to(root):return route.abort()
                if f.is_dir():f=f/"index.html"
                requests.append(u.path)
                if not f.is_file():return route.fulfill(status=404)
                route.fulfill(path=f,content_type=mimetypes.guess_type(f)[0] or "application/octet-stream")
            context.route("**/*",serve);page=context.new_page();page.on("pageerror",lambda error:errors.append(str(error)))
            page.goto(ORIGIN+"/gallery/",wait_until="load")
            cards=page.locator("a.archive-item")
            assert cards.count()==len(entries)
            assert not any(p.startswith("/images/wawona-screenshots/archive-") for p in requests)
            assert not any(p.endswith(("gallery-detail.js","gallery-sharpen.js")) for p in requests)
            initial_requests=len(requests)
            initial_bytes=sum((root/p.lstrip("/")).stat().st_size for p in set(requests) if (root/p.lstrip("/")).is_file())
            thumbnail_requests=sum("/processed_images/archive-" in p for p in requests)
            # Browser lazy thresholds differ; the entire archive must not load initially.
            if len(entries)>12: assert thumbnail_requests < len(entries),thumbnail_requests
            page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}-gallery.png")
            cards.first.scroll_into_view_if_needed()
            page.wait_for_function("e=>e.complete && e.naturalWidth>0",arg=cards.first.locator("img").element_handle())
            page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}-archive-grid.png")
            # Check every approved image in the actual grid, not just one fixture.
            for e in entries:
                card=page.locator("#"+e["slug"])
                img=card.locator("img")
                assert img.get_attribute("alt")==e["alt"]
                assert int(img.get_attribute("width"))==e["asset"]["width"]
                assert int(img.get_attribute("height"))==e["asset"]["height"]
                card.scroll_into_view_if_needed()
                page.wait_for_function("e=>e.complete && e.naturalWidth>0",arg=img.element_handle())
                g=img.evaluate("""e=>{const r=e.getBoundingClientRect(), c=e.closest('.gallery-item').getBoundingClientRect();return {fit:getComputedStyle(e).objectFit,w:r.width,h:r.height,cw:c.width,ch:c.height}}""")
                assert g["fit"]=="contain" and g["w"]<=g["cw"]+2 and g["h"]<=g["ch"]+2,g
            # Cover portrait and landscape from actual approved source.
            representatives={min(entries,key=lambda e:e["asset"]["width"]/e["asset"]["height"])["id"],max(entries,key=lambda e:e["asset"]["width"]/e["asset"]["height"])["id"]}
            for e in entries:
                if e["id"] not in representatives:continue
                card=page.locator("#"+e["slug"]);card.focus();card.press("Enter")
                page.wait_for_function("e=>lightboxImg.complete && lightboxImg.naturalWidth===e[0] && lightboxImg.naturalHeight===e[1]",arg=[e["asset"]["width"],e["asset"]["height"]])
                assert page.locator("#lightboxImg").get_attribute("alt")==e["alt"]
                assert page.locator("#galleryLightbox").get_attribute("aria-hidden")=="false"
                fit=page.locator("#lightboxImg").evaluate("""e=>{const r=e.getBoundingClientRect(),c=e.parentElement.getBoundingClientRect();return {w:r.width,h:r.height,cw:c.width,ch:c.height}}""")
                assert fit["w"]<=fit["cw"]+2 and fit["h"]<=fit["ch"]+2,fit
                page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}-{e['slug'][8:20]}-fit.png")
                page.locator("#zoomIn").click()
                assert page.locator("#zoomLevel").inner_text()=="125%"
                page.wait_for_function("document.querySelector('.lightbox-detail')?.isConnected || devicePixelRatio>=3")
                page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}-{e['slug'][8:20]}-zoom.png")
                page.keyboard.press("Escape")
                assert card.evaluate("e=>e===document.activeElement")
                assert not page.locator(".lightbox-detail").count()
                card.press("Enter");page.locator("#lightboxDetails").wait_for(state="visible")
                page.locator("#lightboxDetails").click();page.wait_for_url("**/gallery/"+e["slug"]+"/")
                assert page.locator("main article img").get_attribute("alt")==e["alt"]
                assert page.locator('meta[property="og:image"]').get_attribute("content")==ORIGIN+e["asset"]["path"]
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
                page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}-{e['slug'][8:20]}-details.png")
                page.goto(ORIGIN+"/gallery/")
            assert not errors,errors
            observations.append({"width":width,"theme":theme,"cards":len(entries),"initialRequests":initial_requests,"initialRawBytes":initial_bytes,"initialArchiveThumbnailRequests":thumbnail_requests})
            context.close()
        context=browser.new_context(viewport={"width":390,"height":900},java_script_enabled=False)
        context.route("**/*",serve);page=context.new_page();page.goto(ORIGIN+"/gallery/")
        assert page.locator("a.archive-item").count()==len(entries)
        page.locator("a.archive-item").first.press("Enter")
        assert "/gallery/archive-" in page.url
        assert page.locator("main article img").count()==1
        context.close()
        browser.close()
    print(json.dumps({"engine":args.engine,"entries":len(entries),"observations":observations},indent=2))
if __name__=="__main__": main()
