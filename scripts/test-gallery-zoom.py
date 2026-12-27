#!/usr/bin/env python3
"""Exercise the real gallery controls and compare matched zoomed image crops.

Build clean site directories with --base-url http://127.0.0.1:18780 (baseline)
    and --base-url http://127.0.0.1:18781 (candidate).
"""
import argparse
import functools
import gzip
import http.server
import io
import json
import math
import statistics
import threading
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def serve(root, port):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=root))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def percentile(values, p):
    return round(sorted(values)[math.ceil(len(values) * p) - 1], 2)


def zoom(page, value):
    return page.locator('#zoomSlider').evaluate('''(el,v) => new Promise(resolve => {
        const start = performance.now(); el.value=v; el.dispatchEvent(new Event('input',{bubbles:true}));
        requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(performance.now()-start)));
    })''', value)


def capture(browser, root, port, candidate, shots, label=None):
    label = label or ('candidate' if candidate else 'baseline')
    results, frames = [], {}
    for dpr in (1, 2, 3):
        viewport = {"width": 1000 if dpr != 3 else 390, "height": 700 if dpr != 3 else 844}
        context = browser.new_context(viewport=viewport, device_scale_factor=dpr, has_touch=dpr == 3,
                                      color_scheme="dark" if dpr != 2 else "light", reduced_motion="reduce")
        page = context.new_page()
        errors, requests = [], []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.on('request', lambda req: requests.append(req.url))
        for image in ('getting-started-macos.jpg', 'getting-started-visionos.jpg', 'support-asteroid-stock-calculator.jpg'):
            page.goto(f'http://127.0.0.1:{port}/gallery/')
            page.locator('.gallery-grid').wait_for()
            page.wait_for_timeout(150)
            assert not any('/gallery-sharpen.js' in url or '/gallery-detail.js' in url for url in requests), 'worker loaded on cold gallery' if not results else 'unexpected worker in cold route'
            item = page.locator(f'.gallery-item[data-src$="{image}"]')
            item.tap() if dpr == 3 else item.click()
            page.wait_for_function('lightboxImg.complete && lightboxImg.naturalWidth > 0')
            page.wait_for_timeout(500)
            assert page.locator('#lightboxImg').evaluate('(el)=>el.currentSrc.endsWith("' + image + '")')
            original_requests = len([u for u in requests if '/images/wawona-screenshots/' in u])
            worker_requests = len([u for u in requests if '/gallery-sharpen.js' in u])
            assert worker_requests == 0
            key = f'{dpr}-{image}'
            for value in (100, 200, 400, 500):
                start = time.monotonic()
                frame_ms = zoom(page, value)
                con = page.locator('#lightboxImgContainer')
                if candidate and value > 100:
                    page.wait_for_function("document.querySelector('.lightbox-detail')?.isConnected")
                page.wait_for_timeout(350)
                state = page.locator('#lightboxImg').evaluate('''img => {
                    const c=img.parentElement.querySelector('canvas'); const box=img.getBoundingClientRect();
                    const r=img.parentElement.getBoundingClientRect();
                    return {natural:[img.naturalWidth,img.naturalHeight], display_image:[box.width,box.height],
                        frame:[r.width,r.height], canvas:c?[c.width,c.height]:null, mode:c?.dataset.mode||null};
                }''')
                if candidate and value > 100:
                    assert state['canvas'] and math.prod(state['canvas']) <= 4_000_000
                    if math.prod(state['canvas']) <= 2_000_000 and max(state['display_image'][i] * dpr / state['natural'][i] for i in (0,1)) > 1.11:
                        page.wait_for_function("document.querySelector('.lightbox-detail')?.dataset.mode === 'sharpened'")
                        state['mode'] = 'sharpened'
                else:
                    assert state['canvas'] is None
                assert original_requests == len([u for u in requests if '/images/wawona-screenshots/' in u]), 'zoom refetched original'
                shot = con.screenshot()
                frames[(key, value)] = shot
                if shots:
                    shots.mkdir(parents=True, exist_ok=True)
                    (shots / f'{label}-{key}-{value}.png').write_bytes(shot)
                results.append({'image':image,'dpr':dpr,'zoom':value,'two_frame_ms':round(frame_ms,2),
                                'capture_elapsed_ms':round((time.monotonic()-start)*1000,2),**state})
            # For the room photograph, move the visible crop off the dark
            # central window onto the actual room texture with real drag events.
            if image == 'getting-started-visionos.jpg' and dpr != 3:
                zoom(page,400)
                bounds=page.locator('#lightboxImgContainer').bounding_box()
                x,y=bounds['x'],bounds['y']+bounds['height']/2
                for fraction in (0.8,0.3):
                    page.mouse.move(x+8,y);page.mouse.down()
                    page.mouse.move(x+8+(bounds['width']-16)*fraction,y,steps=5);page.mouse.up()
                if candidate: page.wait_for_function("document.querySelector('.lightbox-detail')?.isConnected")
                page.wait_for_timeout(500)
                room=page.locator('#lightboxImgContainer').screenshot()
                frames[(key,'room-pan')]=room
                if shots: (shots / f'{label}-{key}-room-pan.png').write_bytes(room)
            # Real mouse pan, keyboard reset, keyboard navigation and rapid switch.
            if dpr != 3:
                bounds=page.locator('#lightboxImgContainer').bounding_box()
                center=(bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2)
                before=page.locator('#lightboxImg').evaluate('el=>el.style.transform')
                page.mouse.move(*center);page.mouse.down();page.mouse.move(center[0]+25,center[1]+10,steps=4);page.mouse.up()
                assert page.locator('#lightboxImg').evaluate('el=>el.style.transform') != before
                if candidate: page.wait_for_function("document.querySelector('.lightbox-detail')?.isConnected")
            page.keyboard.press('0')
            assert page.locator('#zoomLevel').inner_text() == '100%'
            assert not page.locator('.lightbox-detail').count()
            page.locator('#zoomIn').click()
            assert page.locator('#zoomLevel').inner_text() == '125%'
            page.locator('#zoomReset').click()
            assert page.locator('#zoomLevel').inner_text() == '100%'
            if candidate:
                # Native range keyboard and stale-frame suppression during quick
                # changes/switches. Left/Right must change range, not image.
                page.locator('#zoomSlider').focus()
                source=page.locator('#lightboxImg').get_attribute('src')
                page.keyboard.press('ArrowRight')
                assert page.locator('#lightboxImg').get_attribute('src') == source
                page.keyboard.press('0')
                assert not page.locator('.lightbox-detail').count()
            page.locator('#lightboxNext').click()
            page.wait_for_timeout(450)
            assert not page.locator('.lightbox-detail').count()
            page.locator('#lightboxPrev').click()
            page.keyboard.press('Escape')
            assert not page.locator('#galleryLightbox').is_visible()
            assert not page.locator('.lightbox-detail').count()
            assert not errors, errors
            requests.clear()
        context.close()
    return results, frames


def native_boundary(browser, port, candidate):
    """Enter and leave the gallery through actual native route links."""
    origin = f'http://127.0.0.1:{port}'
    context = browser.new_context(viewport={'width':1000,'height':700}, device_scale_factor=2,
                                  color_scheme='light', reduced_motion='reduce')
    page = context.new_page()
    errors, requests = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda request: requests.append(request.url))
    page.goto(origin + '/', wait_until='domcontentloaded')
    page.locator('.lp-hero').wait_for()
    page.evaluate("window.galleryBoundaryProbe = 'home'")
    page.locator('.site-nav a[href="/gallery/"]').first.evaluate('(a)=>a.click()')
    page.wait_for_url(origin + '/gallery/')
    page.locator('.gallery-grid').wait_for()
    assert page.evaluate('typeof window.galleryBoundaryProbe') == 'undefined', 'Gallery entry was not a native document'
    assert not any('/gallery-detail.js' in url or '/gallery-sharpen.js' in url for url in requests), 'Cold boundary loaded zoom code'

    def open_and_zoom(value):
        page.locator('.gallery-item[data-src$="support-asteroid-stock-calculator.jpg"]').click()
        page.wait_for_function('lightboxImg.complete && lightboxImg.naturalWidth > 0')
        page.wait_for_timeout(500)
        zoom(page, value)
        if candidate:
            page.wait_for_function("document.querySelector('.lightbox-detail')?.dataset.mode === 'sharpened'")
        assert page.locator('#zoomLevel').inner_text() == f'{value}%'
        page.keyboard.press('Escape')
        assert not page.locator('#galleryLightbox').is_visible()
        assert not page.locator('.lightbox-detail').count()

    open_and_zoom(400)
    page.evaluate("window.galleryBoundaryProbe = 'gallery'")
    page.locator('.site-nav a[href="/"]').first.evaluate('(a)=>a.click()')
    page.wait_for_url(origin + '/')
    page.locator('.lp-hero').wait_for()
    assert page.evaluate('typeof window.galleryBoundaryProbe') == 'undefined', 'Returning home was not a native document'
    page.go_back(wait_until='domcontentloaded')
    page.wait_for_url(origin + '/gallery/')
    page.locator('.gallery-grid').wait_for()
    open_and_zoom(200)
    assert not errors, errors
    context.close()
    return {'native_entry': True, 'native_exit': True, 'back_lightbox': True}


def stress(browser, port, candidate, cycles=50):
    """Exercise repeated zoom/pan/reset with a worker result possibly in flight."""
    context = browser.new_context(viewport={'width':1000,'height':700}, device_scale_factor=2,
                                  color_scheme='light', reduced_motion='reduce')
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(f'http://127.0.0.1:{port}/gallery/')
    page.locator('.gallery-item[data-src$="support-asteroid-stock-calculator.jpg"]').click()
    page.wait_for_function('lightboxImg.complete && lightboxImg.naturalWidth > 0')
    page.wait_for_timeout(500)
    start = time.monotonic()
    for cycle in range(cycles):
        zoom(page, 500)
        if candidate:
            page.wait_for_function("document.querySelector('.lightbox-detail')?.dataset.mode === 'sharpened'")
        else:
            page.wait_for_timeout(300)
        bounds = page.locator('#lightboxImgContainer').bounding_box()
        x,y = bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2
        page.mouse.move(x,y); page.mouse.down(); page.mouse.move(x+25,y+10,steps=4); page.mouse.up()
        if candidate:
            page.wait_for_function("document.querySelector('.lightbox-detail')?.isConnected")
        else:
            page.wait_for_timeout(150)
        page.keyboard.press('0')
        assert page.locator('#zoomLevel').inner_text() == '100%', cycle
        assert not page.locator('.lightbox-detail').count(), cycle
    assert not errors, errors
    result = {'cycles':cycles,'elapsed_ms':round((time.monotonic()-start)*1000,2)}
    context.close()
    return result


def compare(before, after):
    findings = []
    for key in before:
        a, b = (Image.open(io.BytesIO(x)).convert('RGB') for x in (before[key], after[key]))
        assert a.size == b.size, (key, a.size, b.size)
        # Exclude borders and compare the actual rendered central crop, including
        # subpixel positioning. This is not a synthetic image or a sharpness score.
        box = (a.width//4, a.height//4, a.width*3//4, a.height*3//4)
        delta = ImageStat.Stat(ImageChops.difference(a.crop(box), b.crop(box))).mean
        if key[1] == 100: assert sum(delta)/3 < 0.25, ('changed 100% crop',key,delta)
        findings.append({'image_dpr':key[0],'zoom':key[1],'mean_abs_rgb_delta':round(sum(delta)/3,3)})
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-dir', type=Path, required=True)
    parser.add_argument('--candidate-dir', type=Path, required=True)
    parser.add_argument('--engine', choices=('chromium','firefox','webkit'), default='chromium')
    parser.add_argument('--browser')
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--report', type=Path)
    args=parser.parse_args()
    servers=[serve(args.baseline_dir,18780),serve(args.candidate_dir,18781)]
    try:
        with sync_playwright() as pw:
            browser=getattr(pw,args.engine).launch(executable_path=args.browser,args=['--no-sandbox'] if args.engine=='chromium' else [])
            base_has_refinement = (args.baseline_dir / "js/gallery-detail.js").is_file()
            base,bf=capture(browser,args.baseline_dir,18780,base_has_refinement,args.screenshots,"baseline")
            final,ff=capture(browser,args.candidate_dir,18781,True,args.screenshots)
            base_stress=stress(browser,18780,base_has_refinement)
            candidate_stress=stress(browser,18781,True)
            base_boundary=native_boundary(browser,18780,base_has_refinement)
            candidate_boundary=native_boundary(browser,18781,True)
            browser.close()
        report={'engine':args.engine,'baseline':base,'candidate':final,'comparison':compare(bf,ff),'stress':{'baseline':base_stress,'candidate':candidate_stress},'native_boundary':{'baseline':base_boundary,'candidate':candidate_boundary}}
        for label,rows in [('baseline',base),('candidate',final)]:
            timing=[r['two_frame_ms'] for r in rows]
            print(label, len(rows), 'captures; two-frame median/p95',round(statistics.median(timing),2),percentile(timing,.95))
        print('Repeated 500% pan/reset stress:',base_stress,candidate_stress)
        print('Native home/gallery/back lightbox:',base_boundary,candidate_boundary)
        if args.report:
            args.report.parent.mkdir(parents=True,exist_ok=True)
            args.report.write_text(json.dumps(report,indent=2)+'\n')
    finally:
        for server in servers:server.shutdown()


if __name__=='__main__': main()
