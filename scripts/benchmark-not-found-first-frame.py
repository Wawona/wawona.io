#!/usr/bin/env python3
"""Matched old/new 404 cold draw submissions; local controlled network fixture.

Baseline's original Three.js dependency must be provided at the exact SHA below;
only its URL is redirected to the same fixture origin (conservative: no CDN DNS/TLS).
"""
import argparse
from functools import partial
import hashlib
import http.server
import json
import mimetypes
from pathlib import Path
import re
import statistics
import threading
import time

from playwright.sync_api import sync_playwright

THREE_SHA = "ce1fa418de16a19495a9f72495580e3015d7745c296d3ce0485897f902ddedfb"
OBSERVE = """(() => {
  window.cubeTimes = [];
  const draw = WebGL2RenderingContext.prototype.drawArrays;
  WebGL2RenderingContext.prototype.drawArrays = function(...args) {
    const rv = draw.apply(this,args);
    if (this.canvas.classList.contains("not-found-cube") && window.cubeTimes.length < 2)
      window.cubeTimes.push(performance.now());
    return rv;
  };
})()"""


def serve(root, three):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            file = root / path.lstrip("/")
            if path == "/missing-cube":
                file = root / "404.html"
            if path == "/fixture-three.js":
                data, mime = three, "text/javascript"
            elif file.is_file():
                data, mime = file.read_bytes(), mimetypes.guess_type(file)[0] or "application/octet-stream"
                if path == "/missing-cube":
                    data = data.replace(b"https://wawona.io", origin.encode())
                elif path == "/js/not-found-cube.js":
                    data = data.replace(b"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js",
                                        (origin + "/fixture-three.js").encode())
            else:
                self.send_error(404)
                return
            # Controlled service latency and bandwidth, raw bytes to avoid
            # relying on server gzip variation. Same conditions for both sides.
            time.sleep(.040)
            self.send_response(404 if path == "/missing-cube" else 200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                for i in range(0,len(data),32768):
                    self.wfile.write(data[i:i+32768])
                    self.wfile.flush()
                    time.sleep(len(data[i:i+32768]) / 2_000_000)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    origin = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server,origin


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--three", type=Path, required=True)
    parser.add_argument("--browser")
    parser.add_argument("--runs",type=int,default=5)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    three=args.three.read_bytes()
    assert hashlib.sha256(three).hexdigest()==THREE_SHA
    servers,origins={},{}
    for label,root in (("before",args.before),("after",args.after)):
        servers[label],origins[label]=serve(root.resolve(),three)
    rec=[]
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=args.browser,args=["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
            try:
                for run in range(args.runs):
                    for label in (("before","after") if run%2==0 else ("after","before")):
                        context=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=2,has_touch=True)
                        page=context.new_page()
                        page.add_init_script(OBSERVE)
                        page.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"),lambda r:r.abort())
                        cdp=context.new_cdp_session(page)
                        cdp.send("Emulation.setCPUThrottlingRate",{"rate":2})
                        started=time.monotonic()
                        response=page.goto(origins[label]+"/missing-cube",wait_until="commit")
                        assert response.status==404
                        page.wait_for_function("window.cubeTimes.length===2",timeout=15000)
                        measured=page.evaluate("""() => ({
                          first:window.cubeTimes[0],second:window.cubeTimes[1],
                          firstContent:performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? null,
                          ready:document.readyState,
                          resources:performance.getEntriesByType('resource').map(r=>[new URL(r.name).pathname,r.encodedBodySize])
                        })""")
                        record=dict(run=run,label=label,**measured)
                        rec.append(record)
                        print(json.dumps(record),flush=True)
                        context.close()
            finally:
                browser.close()
    finally:
        for s in servers.values():s.shutdown();s.server_close()
    for label in ("before","after"):
        for metric in ("first","second"):
            numbers=[r[metric] for r in rec if r["label"]==label]
            print(label,metric,"median",round(statistics.median(numbers),1),"max",round(max(numbers),1))
    if args.output:args.output.write_text(json.dumps(rec,indent=2)+"\n")


if __name__=="__main__":main()
