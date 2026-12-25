#!/usr/bin/env python3
"""Verify the 404 card before the HTML parser receives the canvas or renderer."""
import argparse
import hashlib
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import threading

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location("cube", Path(__file__).with_name("test-not-found-first-frame.py"))
cube = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cube)


def serve(root):
    arrived = [threading.Event() for _ in range(5)]
    release = [threading.Event() for _ in range(5)]

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path.split("?", 1)[0] != "/missing-cube-stages":
                return super().do_GET()
            html = (root / "404.html").read_bytes().replace(b"https://wawona.io", origin.encode())
            card = re.search(b'<div class="lp-showcase-frame not-found-window">', html)
            title_end = html.index(b"</span></div>", html.index(b"lp-showcase-bar-title", card.end())) + len(b"</span></div>")
            script_start = html.index(b"<script>", title_end)
            script_end = html.index(b"</script>", script_start) + len(b"</script>")
            boundaries = [card.end(), title_end, script_start,
                          (script_start + script_end) // 2, script_end, len(html)]
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            cursor = 0
            try:
                for stage, end in enumerate(boundaries):
                    self.wfile.write(html[cursor:end]); self.wfile.flush()
                    cursor = end
                    if stage < 5:
                        arrived[stage].set()
                        if not release[stage].wait(20):
                            break
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, origin, arrived, release


def screenshot(card):
    return Image.open(io.BytesIO(card.screenshot(timeout=6000))).convert("RGB")


def scene(image, box):
    # Crop the body (the header has colored traffic lights, not scene pixels).
    h = round(image.height * box["body"] / box["h"])
    return image.crop((2, image.height-h+2, image.width-2, image.height-2))


def colored_fraction(image):
    colors = image.get_flattened_data()
    return sum(max(c)-min(c) > 30 for c in colors) / (image.width * image.height)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--built-dir", type=Path, default=Path("public"))
    p.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    p.add_argument("--browser")
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--width", type=int, choices=(320,390,430,1440))
    p.add_argument("--screenshots", type=Path, required=True)
    p.add_argument("--expect-broken", action="store_true")
    args = p.parse_args()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    if not args.expect_broken:
        poster = json.loads((Path(__file__).parent.parent / "data/not-found-poster.json").read_text())
        import base64
        bitmap = base64.b64decode(poster["base64"], validate=True)
        assert hashlib.sha256(bitmap).hexdigest() == poster["webp_sha256"]
        assert Image.open(io.BytesIO(bitmap)).size == (poster["width"], poster["height"])
    server, origin, arrived, release = serve(args.built_dir.resolve())
    os.environ["PW_TEST_SCREENSHOT_NO_FONTS_READY"] = "1"
    records = []
    with sync_playwright() as pw:
        options = {"executable_path": args.browser} if args.browser else {}
        if args.engine == "chromium":
            options["args"] = ["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle",
                               "--use-angle=swiftshader","--enable-unsafe-swiftshader"]
        elif args.engine == "firefox":
            options["firefox_user_prefs"] = {"webgl.disabled":False,"webgl.force-enabled":True}
        browser = getattr(pw,args.engine).launch(**options)
        try:
            for width, height, dpr in ((320,700,2),(390,844,2),(430,932,3),(1440,900,1)):
                if args.width and width != args.width:
                    continue
                for theme in ("light","dark"):
                    for motion in ("reduce","no-preference"):
                        ctx = browser.new_context(viewport={"width":width,"height":height},
                                                  device_scale_factor=dpr,color_scheme=theme,
                                                  reduced_motion=motion,has_touch=width<769)
                        page = ctx.new_page()
                        page.add_init_script(f"({cube.OBSERVE})()")
                        page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r:r.abort())
                        errors=[]
                        page.on("pageerror",lambda err:errors.append(str(err)))
                        for run in range(args.runs):
                            for event in arrived+release: event.clear()
                            errors.clear()
                            res = page.reload(wait_until="commit") if run else page.goto(origin+"/missing-cube-stages",wait_until="commit")
                            assert res and res.status==404
                            card = page.locator(".not-found-window")
                            vals=[]; images={}
                            for stage in range(5):
                                assert arrived[stage].wait(5)
                                card.wait_for(state="visible")
                                if stage == 1:
                                    page.locator(".lp-showcase-bar-title").wait_for(state="visible")
                                if stage == 2 and not args.expect_broken:
                                    page.locator(".not-found-cube").wait_for(state="attached")
                                if stage==4:
                                    page.wait_for_function("window.cubeDraws.length >= 1")
                                # Observe a paint opportunity without relying upon parser completion.
                                page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                                box=card.evaluate("""e=>{
                                  const r=e.getBoundingClientRect();
                                  const s=getComputedStyle(e); const b=e.querySelector('.not-found-window-body');
                                  const bw=r.width-parseFloat(s.borderLeftWidth)-parseFloat(s.borderRightWidth);
                                  const top=document.querySelector('.site-top').getBoundingClientRect();
                                  const nav=document.querySelector('.site-nav').getBoundingClientRect();
                                  const banner=document.querySelector('.donate-banner').getBoundingClientRect();
                                  return {x:r.x,y:r.y,w:r.width,h:r.height,
                                    chromeX:top.x,chromeWidth:top.width,navX:nav.x,navWidth:nav.width,bannerHeight:banner.height,
                                    body:b?b.getBoundingClientRect().height:Math.max(200,bw*9/16),
                                    chrome:document.querySelector(".site-top").getBoundingClientRect().height,bodyHeight:document.body.getBoundingClientRect().height,mainHeight:document.querySelector("#spa-main").getBoundingClientRect().height,draws:window.cubeDraws.length,ready:document.readyState};
                                }""")
                                vals.append(box)
                                assert box["ready"]=="loading",box
                                if not args.expect_broken:
                                    assert abs(box["chromeX"])<=1 and abs(box["chromeWidth"]-width)<=1,box
                                    assert abs(box["navX"]-box["x"])<=1 and abs(box["navWidth"]-box["w"])<=1 and box["bannerHeight"]>0,box
                                if stage<4:
                                    assert box["draws"]==0,box
                                # Record every paint boundary for representative baseline/mobile and desktop.
                                capture = stage in (1,4) or (width in (390,430,1440) and theme=="dark" and motion=="reduce" and run==0)
                                if capture and not (args.expect_broken and stage==0):
                                    im=screenshot(card); images[stage]=im
                                    if width in (390,430,1440) and theme=="dark" and motion=="reduce" and run==0:
                                        im.save(args.screenshots/f"{args.engine}-{width}-stage{stage}.png")
                                        page.screenshot(path=str(args.screenshots/f"{args.engine}-{width}-stage{stage}-viewport.png"),timeout=6000)
                                    if not args.expect_broken:
                                        assert colored_fraction(scene(im,box)) > .08, (stage,box)
                                release[stage].set()
                            page.wait_for_load_state("load")
                            page.evaluate("document.fonts.ready")
                            page.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                            final = card.bounding_box()
                            assert final
                            footer=page.evaluate("""()=>{
                              const f=document.querySelector('.site-footer').getBoundingClientRect();
                              const m=document.querySelector('#spa-main').getBoundingClientRect();
                              return {y:f.y,h:f.height,bottom:f.bottom,mainBottom:m.bottom,
                                scrollHeight:document.documentElement.scrollHeight};
                            }""")
                            if width in (390,430,1440) and theme=="dark" and motion=="reduce" and run==0:
                                page.screenshot(path=str(args.screenshots/f"{args.engine}-{width}-stage5-viewport.png"),timeout=6000)
                            expected=vals[-1]
                            shift=max(abs(v[k]-expected[k]) for v in vals for k in ("x","y","w","h"))
                            settled_shift=max(abs(final[k if k in ("x","y") else {"w":"width","h":"height"}[k]]-expected[k]) for k in ("x","y","w","h"))
                            if args.expect_broken:
                                assert shift>100,(vals,shift)
                            else:
                                assert shift<=1 and settled_shift<=1,(vals,final,shift,settled_shift)
                                assert abs(footer["y"]-footer["mainBottom"])<=1 and footer["h"]>0 and footer["bottom"]<=footer["scrollHeight"]+1,footer
                                if motion=="reduce":
                                    a=scene(images[1],vals[1]); b=scene(images[4],vals[4]).resize(a.size)
                                    mae=sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
                                    assert mae<10,(width,mae)
                                else:
                                    page.wait_for_function("window.cubeDraws.length >= 8")
                                    f=page.evaluate("window.cubeDraws.slice(0,8)")
                                    assert any(x["samples"]!=f[0]["samples"] for x in f[1:])
                                assert not errors,errors
                            rec={"width":width,"theme":theme,"motion":motion,"run":run,
                                 "stages":vals,"shift":shift,"settledShift":settled_shift,"footer":footer,
                                 "reducedSceneRgbMae":mae if motion=="reduce" and not args.expect_broken else None}
                            records.append(rec); print(json.dumps(rec),flush=True)
                        ctx.close()
        finally:
            for event in release: event.set()
            browser.close();server.shutdown()
    (args.screenshots/"parser-stage-metrics.json").write_text(json.dumps(records,indent=2))
    print(f"{args.engine}: {len(records)} staged streamed reloads PASS")


if __name__=="__main__":
    main()
