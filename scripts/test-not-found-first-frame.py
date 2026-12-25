#!/usr/bin/env python3
"""Prove the 404's real first GPU frame and motion while the HTML tail is withheld."""
import argparse
import http.server
import json
import os
import pathlib
import re
import threading

from playwright.sync_api import sync_playwright

OBSERVE = r"""() => {
  window.cubeDraws = [];
  window.firstCubeTime = null;
  const positions = [[.5,.5],[.45,.4],[.55,.6],[.5,.35]];
  function report(canvas, backend, samples) {
    if (!window.firstCubeTime) window.firstCubeTime = performance.now();
    if (window.cubeDraws.length < 90) window.cubeDraws.push({
      time:performance.now(), samples, backend,
      ready:document.readyState, w:canvas.width, h:canvas.height
    });
  }
  if (window.WebGL2RenderingContext) {
    const original = WebGL2RenderingContext.prototype.drawArrays;
    WebGL2RenderingContext.prototype.drawArrays = function (...args) {
      const result = original.apply(this, args);
      if (!this.canvas.classList.contains("not-found-cube") || window.cubeDraws.length >= 90) return result;
      const pixels = new Uint8Array(4);
      const samples = positions.map(([x,y]) => {
        this.readPixels(Math.floor(this.canvas.width*x), Math.floor(this.canvas.height*y),
                        1,1,this.RGBA,this.UNSIGNED_BYTE,pixels);
        return [...pixels.slice(0,3)];
      });
      report(this.canvas, "webgl2", samples);
      return result;
    };
  }
  const put = CanvasRenderingContext2D.prototype.putImageData;
  CanvasRenderingContext2D.prototype.putImageData = function (image, ...args) {
    const result = put.call(this, image, ...args);
    if (this.canvas.classList.contains("not-found-cube") && window.cubeDraws.length < 90) {
      report(this.canvas,"software",positions.map(([x,y]) => {
        const i=(Math.floor(y*image.height)*image.width+Math.floor(x*image.width))*4;
        return [...image.data.slice(i,i+3)];
      }));
    }
    return result;
  };
}"""


def serve(root):
    release, prefix, complete = threading.Event(), threading.Event(), threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path.split("?", 1)[0] != "/missing-cube-proof":
                return super().do_GET()
            html = (root / "404.html").read_bytes().replace(b"https://wawona.io", origin.encode())
            start = html.index(b'not-found-header')
            end = html.index(b"</main>", start) + len(b"</main>")
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(html[:end])
                self.wfile.flush()
                prefix.set()
                release.wait(20)
                self.wfile.write(html[end:])
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                complete.set()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, origin, release, prefix, complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--built-dir", type=pathlib.Path, default=pathlib.Path("public"))
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--browser")
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--screenshots", type=pathlib.Path)
    parser.add_argument("--expect-broken", action="store_true", help="Record the original deferred renderer's blank streamed frame")
    args = parser.parse_args()
    root = args.built_dir.resolve()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    server, origin, release, prefix, complete = serve(root)
    records = []
    os.environ["PW_TEST_SCREENSHOT_NO_FONTS_READY"] = "1"
    try:
        with sync_playwright() as p:
            options = {"executable_path": args.browser} if args.browser else {}
            if args.engine == "chromium":
                options["args"] = ["--no-sandbox", "--disable-dev-shm-usage",
                                   "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
            elif args.engine == "firefox":
                options["firefox_user_prefs"] = {"webgl.disabled": False, "webgl.force-enabled": True}
            browser = getattr(p, args.engine).launch(**options)
            try:
                for width, height, dpr in ((390, 844, 2), (1440, 900, 1)):
                    for theme in ("light", "dark"):
                        for motion in ("reduce", "no-preference"):
                            ctx = browser.new_context(viewport={"width": width, "height": height},
                                                      device_scale_factor=dpr, color_scheme=theme,
                                                      reduced_motion=motion, has_touch=width < 769)
                            page = ctx.new_page()
                            page.add_init_script(f"({OBSERVE})()")
                            page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r: r.abort())
                            requests, errors = [], []
                            page.on("request", lambda req: requests.append(req.url))
                            page.on("pageerror", lambda err: errors.append(str(err)))
                            for run in range(args.runs):
                                release.clear(); prefix.clear(); complete.clear()
                                requests.clear(); errors.clear()
                                response = (page.reload(wait_until="commit") if run else
                                            page.goto(origin + "/missing-cube-proof", wait_until="commit"))
                                assert response and response.status == 404
                                assert prefix.wait(5)
                                page.locator(".not-found-header").wait_for(state="visible")
                                if args.expect_broken:
                                    page.wait_for_timeout(300)
                                    assert not page.evaluate("window.cubeDraws.length")
                                else:
                                    page.wait_for_function("window.cubeDraws.length >= 1")
                                    if motion == "no-preference":
                                        page.wait_for_function("window.cubeDraws.length >= 8")
                                    first = page.evaluate("window.cubeDraws[0]")
                                    assert first["ready"] == "loading", first
                                    assert (first["w"] > 200 and first["h"] > 150), first
                                    shape = page.locator(".not-found-window-body").evaluate("""e => {
                                      const rect=e.getBoundingClientRect();
                                      return {w:rect.width,h:rect.height};
                                    }""")
                                    expected_h=max(200,shape["w"]*9/16)
                                    assert abs(shape["h"]-expected_h)<=2, shape
                                    assert abs(first["w"]/first["h"]-shape["w"]/shape["h"])<=.03, (first,shape)
                                    # Gray = 128,128,128 background; a real coloured
                                    # surface must already occupy at least one sample.
                                    assert any(max(abs(c - 128) for c in rgb) > 20 for rgb in first["samples"]), first
                                    assert page.evaluate("!!performance.getEntriesByName('wawona-404-cube-first-frame').length")
                                    # Preserve the independent banner/root fix:
                                    # a 404 is not the root-section home page.
                                    assert not page.evaluate("document.documentElement.classList.contains('layout-home')")
                                    assert page.locator("#donationBanner").count() == 1
                                    if motion == "no-preference":
                                        assert page.evaluate("new Set(window.cubeDraws.map(d => JSON.stringify(d.samples))).size >= 2")
                                    else:
                                        page.wait_for_timeout(200)
                                        assert page.evaluate("window.cubeDraws.length") == 1
                                    assert not any("cdn.jsdelivr" in url or "not-found-cube.js" in url or
                                                   "/images/404/" in url for url in requests), requests
                                    assert not errors, errors
                                assert page.evaluate("document.readyState") == "loading"
                                assert not complete.is_set()
                                if run == 0 and args.screenshots:
                                    page.locator(".not-found-window-body").screenshot(
                                        path=str(args.screenshots / f"{args.engine}-{theme}-{width}-{motion}-prefix.png"),
                                        animations="allow", timeout=5000)
                                sample = page.evaluate("window.cubeDraws.slice(0,8)")
                                rec = dict(width=width, height=height, dpr=dpr, theme=theme, motion=motion,
                                           run=run, frames=sample, documentReadyState="loading")
                                records.append(rec)
                                print(json.dumps(rec), flush=True)
                                release.set()
                                page.wait_for_load_state("load")
                                assert page.locator(".not-found-sr").inner_text() == "404 Page not found"
                                assert page.locator(".lp-showcase-bar-title").inner_text() == "404 Page not found"
                            ctx.close()
                if not args.expect_broken:
                    # A device without GL renders exactly the same moving cube
                    # through bounded software rasterization. Nothing is fetched.
                    ctx = browser.new_context(viewport={"width":390,"height":844}, device_scale_factor=3)
                    page = ctx.new_page()
                    page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r: r.abort())
                    page.add_init_script(f"({OBSERVE})()")
                    page.add_init_script("""(() => {
                      const get = HTMLCanvasElement.prototype.getContext;
                      HTMLCanvasElement.prototype.getContext = function(type, ...args) {
                        if (type === 'webgl2') return null;
                        return get.call(this,type,...args);
                      };
                    })()""")
                    release.clear(); prefix.clear(); complete.clear()
                    page.goto(origin + "/missing-cube-proof", wait_until="commit")
                    assert prefix.wait(5)
                    page.wait_for_function("window.cubeDraws.length >= 8")
                    software = page.evaluate("window.cubeDraws.slice(0,8)")
                    assert all(d["backend"]=="software" and d["ready"]=="loading" for d in software), software
                    assert len({tuple(tuple(s) for s in frame["samples"]) for frame in software}) >= 3, software
                    assert max(software[0]["w"],software[0]["h"]) == 512, software
                    assert any(max(abs(c-128) for c in rgb)>20 for rgb in software[0]["samples"]), software
                    if args.screenshots:
                        page.locator(".not-found-window-body").screenshot(path=str(args.screenshots / f"{args.engine}-software-prefix.png"),timeout=5000)
                    release.set(); page.wait_for_load_state("load")
                    ctx.close()
                    # Confirm actual WebGL context loss switches to the live
                    # fallback where the engine supports WEBGL_lose_context.
                    ctx = browser.new_context(viewport={"width":390,"height":844}, reduced_motion="reduce")
                    page = ctx.new_page()
                    page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r: r.abort())
                    page.add_init_script(f"({OBSERVE})()")
                    release.set()
                    page.goto(origin + "/missing-cube-proof", wait_until="domcontentloaded")
                    page.wait_for_function("window.cubeDraws.length > 0")
                    lost = page.evaluate("""() => {
                      if (window.cubeDraws[0].backend !== "webgl2") return false;
                      const gl = document.querySelector(".not-found-cube").getContext("webgl2");
                      const extension = gl.getExtension("WEBGL_lose_context");
                      if (!extension) return false;
                      extension.loseContext(); return true;
                    }""")
                    if lost:
                        page.wait_for_function("window.cubeDraws.some(d => d.backend === 'software')")
                        assert page.locator(".not-found-cube").count() == 1
                        print(args.engine, "actual context loss → software frame: PASS", flush=True)
                    else:
                        print(args.engine, "context-loss extension unavailable; explicit no-GL path verified", flush=True)
                    ctx.close()
                    # No script is an honest textual 404, not an empty card.
                    ctx = browser.new_context(java_script_enabled=False)
                    page = ctx.new_page()
                    page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r: r.abort())
                    release.set()
                    page.goto(origin + "/missing-cube-proof", wait_until="domcontentloaded")
                    assert page.locator(".not-found-fallback").is_visible()
                    assert page.locator(".not-found-sr").inner_text() == "404 Page not found"
                    ctx.close()
                if args.screenshots:
                    (args.screenshots / "metrics.json").write_text(json.dumps(records, indent=2) + "\n")
            finally:
                browser.close()
    finally:
        release.set()
        server.shutdown()
        server.server_close()
    print(f"{args.engine}: {len(records)} streamed 404 cases PASS")


if __name__ == "__main__":
    main()
