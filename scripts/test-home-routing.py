#!/usr/bin/env python3
"""Prove home route teardown, first-paint geometry, and native fallback."""
import argparse
import json
import pathlib
import mimetypes
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright

INIT = """() => {
    window.homeDocumentKey = Math.random();
    window.homeResources = {signals: [], intervals: new Set(), observers: new Set(), fetches: []};
    const resources = window.homeResources;
    const add = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function(name, cb, opts) {
        if (opts?.signal && !resources.signals.includes(opts.signal)) resources.signals.push(opts.signal);
        return add.call(this, name, cb, opts);
    };
    const interval = window.setInterval, clear = window.clearInterval;
    window.setInterval = function(cb, delay, ...args) {
        const id = interval(cb, delay, ...args);
        if (delay === 6500 || delay === 7000) resources.intervals.add(id);
        return id;
    };
    window.clearInterval = function(id) { resources.intervals.delete(id); return clear(id); };
    const IO = window.IntersectionObserver;
    window.IntersectionObserver = class extends IO {
        constructor(cb, opts) {
            super(cb, opts);
            if (opts?.rootMargin === '0px 0px -30px 0px') resources.observers.add(this);
        }
        disconnect() { resources.observers.delete(this); return super.disconnect(); }
    };
    const fetch = window.fetch;
    window.fetch = function(url, opts) {
        if (String(url).includes('api.github.com/repos/Wawona/Wawona/releases?')) resources.fetches.push(opts?.signal);
        return fetch.apply(this, arguments);
    };
}"""
GEOMETRY = """() => {
    const rect = sel => document.querySelector(sel).getBoundingClientRect();
    const title = rect('.lp-hero-title'), hero = rect('.lp-hero-inner');
    const banner = rect('.donate-banner'), nav = rect('.site-nav');
    return [title.width, title.height, hero.width, hero.x, document.querySelector('.lp-hero-actions').offsetTop,
            banner.x, banner.y, banner.width, banner.height, nav.y, nav.height];
}"""
FAQ_GEOMETRY = """() => [...document.querySelectorAll('.faq-content details > summary')].map(e => {
    const button=e.querySelector('.faq-share'), b=button.getBoundingClientRect(), r=e.getBoundingClientRect();
    return [r.height,r.width,b.width,b.height,b.x-r.x,Number(button.dataset.faqShareMeasured)];
})"""
RESOURCES = """() => {
    const r = homeResources;
    return {activeSignals:r.signals.filter(s=>!s.aborted).length, intervals:r.intervals.size,
            observers:r.observers.size, activeFetches:r.fetches.filter(s=>s&&!s.aborted).length,
            abortedFetches:r.fetches.filter(s=>s?.aborted).length,
            mounted: Boolean(window.unmountHomepage)};
}"""


def state(page, path):
    page.wait_for_url(lambda url: urlparse(url).path == path)
    page.wait_for_function("""path => location.pathname === path &&
        !document.querySelector('#spa-main').hasAttribute('aria-busy') &&
        Boolean(document.querySelector('.lp-hero')) === (path === '/')""", arg=path)
    page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")


def settled_faq(page):
    page.evaluate('document.fonts.ready')
    page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    # Canonical FAQ load may animate from the font fallback measurement to the
    # loaded-font width. Compare the actual settled geometry, not a random
    # sample halfway through a native CSS width transition.
    page.evaluate("() => Promise.all([...document.querySelectorAll('.faq-share-labels')].flatMap(e => e.getAnimations()).map(animation => animation.finished.catch(() => {})))")
    page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    return page.evaluate(FAQ_GEOMETRY)


def visit(page, path):
    # Use the actual shared anchor. A programmatic click tests the router,
    # including hard boundary fallback without mobile-menu animation timing.
    page.locator(f'.site-nav a[href="{path}"]').first.evaluate('(a)=>a.click()')
    state(page, path)


def begin(page, origin, path='/'):
    page.goto(origin+path, wait_until='domcontentloaded')
    state(page, path)
    page.evaluate('document.fonts.ready')


def fixture(context, build, requests, held=None, parser_hold=None):
    build = build.resolve()
    def serve(route):
        u = urlparse(route.request.url)
        if u.netloc != 'wawona.io':
            if u.netloc == 'api.github.com':
                requests.append(route.request.url)
                if held is not None and not held:
                    held.append(route)
                    return
            return route.abort()
        if parser_hold is not None and not parser_hold and u.path == '/js/cinematic.js':
            parser_hold.append(route)
            return
        path = (build / unquote(u.path).lstrip('/')).resolve()
        if not path.is_relative_to(build): return route.abort()
        if path.is_dir(): path /= 'index.html'
        if not path.is_file(): return route.fulfill(status=404)
        return route.fulfill(path=path, content_type=mimetypes.guess_type(path)[0] or 'application/octet-stream')
    context.route('**/*', serve)


def scenario(browser, args, origin, width, theme, reduced):
    context = browser.new_context(viewport={"width": width, "height": 844},
                                  color_scheme=theme, reduced_motion=reduced,
                                  has_touch=width < 768)
    context.add_init_script("(" + INIT + ")()")
    if args.engine=='chromium': context.grant_permissions(['clipboard-read','clipboard-write'])
    # External release calls are isolated; all real site assets use this build.
    requests, errors, held, failures = [], [], [], []
    page = context.new_page()
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('requestfailed', lambda request: failures.append(request.url))
    fixture(context,args.build,requests,held)
    try:
        begin(page, origin, '/faq/')
        direct_faq = settled_faq(page)
        assert direct_faq and all(g[-1] == 1 for g in direct_faq)
        if args.screenshots and reduced=='reduce':
            page.screenshot(path=args.screenshots/f'{args.engine}-{width}-{theme}-faq-direct.png', animations='disabled')
        begin(page, origin)
        key = page.evaluate('homeDocumentKey')
        before = page.evaluate(GEOMETRY)
        mount = page.evaluate(RESOURCES)
        assert mount['mounted'] and mount['intervals'] == 1 and mount['observers'] == 1, mount
        first = page.locator('.lp-showcase-dot').nth(1)
        first.scroll_into_view_if_needed()
        first.click()
        page.wait_for_function("document.querySelector('.lp-showcase-slide.active')===document.querySelectorAll('.lp-showcase-slide')[1]")
        page.wait_for_timeout(220)
        assert page.locator('#showcaseBarTitle').inner_text() == page.locator('.lp-showcase-slide.active').get_attribute('data-title')
        # Capture the old carousel as a detached node to catch accidental callbacks.
        page.evaluate("""() => {window.oldCarousel = document.querySelector('#showcaseTrack');
            window.oldTitle = document.querySelector('#showcaseBarTitle'); window.oldRelease = document.querySelector('#releases-list');}""")
        scroll = page.evaluate('window.scrollY')
        for i in range(6):
            dest = '/docs/' if i%2==0 else '/faq/'
            visit(page, dest)
            assert page.evaluate('homeDocumentKey') == key
            if dest == '/faq/':
                page.evaluate('document.fonts.ready')
                first_routed = page.evaluate(FAQ_GEOMETRY)
                routed_faq = settled_faq(page)
                for geometry in (first_routed,routed_faq):
                    assert len(geometry) == len(direct_faq)
                    assert all(abs(a-b) <= 1 for row,expected in zip(geometry,direct_faq)
                               for a,b in zip(row,expected)), (geometry,direct_faq)
                if args.screenshots and reduced=='reduce' and i==1:
                    page.screenshot(path=args.screenshots/f'{args.engine}-{width}-{theme}-faq-routed.png', animations='disabled')
            off = page.evaluate(RESOURCES)
            assert off['activeSignals'] == mount['activeSignals'] - 1, off
            assert not off['mounted'] and off['observers'] == off['intervals'] == off['activeFetches'] == 0, off
            if i == 0:
                page.wait_for_timeout(50)
                assert held and any('api.github.com/repos/Wawona/Wawona/releases?' in url for url in failures), failures
                assert 'Loading releases' in page.evaluate('oldRelease.textContent')
                # Respond to the stale intercepted request after cancellation. Its old
                # DOM node must still have the original loading text.
                try:
                    held[0].fulfill(status=200, json=[{'name':'STALE RESPONSE','tag_name':'v1','published_at':'2026-01-01','html_url':'https://github.com/Wawona/Wawona/releases'}])
                except Exception:
                    pass  # The browser has already aborted the intercepted request.
                detached = page.evaluate("({html:oldCarousel.innerHTML,title:oldTitle.textContent})")
                page.mouse.move(40, 40)
                page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
                page.wait_for_timeout(220)
                assert page.evaluate("({html:oldCarousel.innerHTML,title:oldTitle.textContent})") == detached
                assert 'Loading releases' in page.evaluate('oldRelease.textContent')
                page.evaluate('delete window.oldCarousel; delete window.oldTitle; delete window.oldRelease')
            page.go_back(wait_until='domcontentloaded')
            state(page, '/')
            assert page.evaluate('homeDocumentKey') == key
            page.evaluate('document.fonts.ready')
            current = page.evaluate(GEOMETRY)
            # Ignore position relative to scroll (banner can be sticky); dimensions and hero relative CTA remain exact.
            assert all(abs(current[n]-before[n]) <= 1 for n in (0,1,2,3,4,7,8,10)), (before,current)
            if i == 0:
                assert abs(page.evaluate("window.scrollY")-scroll) <= 8, (scroll,page.evaluate("window.scrollY"))
            on = page.evaluate(RESOURCES)
            assert on['activeSignals'] == mount['activeSignals'] and on['intervals'] == 1 and on['observers'] == 1, on
            assert on['abortedFetches'] == 2*i+1, on
            # Browser forward restores the same page in the same document.
            page.go_forward(wait_until='domcontentloaded')
            state(page, dest)
            assert page.evaluate('homeDocumentKey') == key
            assert page.evaluate(RESOURCES)['intervals'] == 0
            page.go_back(wait_until='domcontentloaded')
            state(page, '/')
            # Each cycle now had two mounts/teardowns, count on next loop.
            mount=page.evaluate(RESOURCES)
            if i == 0 and args.screenshots:
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=args.screenshots/f'{args.engine}-{width}-{theme}-{reduced}-returned.png', animations='disabled')
        # FAQ native disclosure and Share still work after the new home route.
        visit(page, '/faq/')
        first = page.locator('.faq-content details').first
        summary = first.locator('summary')
        summary.focus()
        page.keyboard.press('Enter')
        assert first.get_attribute('open') is not None
        page.keyboard.press('Space')
        assert first.get_attribute('open') is None
        first.locator('.faq-share').focus()
        page.keyboard.press('Enter')
        ident = first.get_attribute('id')
        page.wait_for_url(origin+'/faq/#'+ident)
        assert first.get_attribute('open') is not None
        if args.engine=='chromium':
            assert page.evaluate('navigator.clipboard.readText()') == origin+'/faq/#'+ident
        page.go_back(wait_until='domcontentloaded')
        state(page,'/')
        # A delayed clipboard response from the departed FAQ must not replace
        # the current home URL or reopen a removed disclosure.
        visit(page,'/faq/')
        page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
            value: {writeText: () => new Promise(resolve => window.finishStaleCopy = resolve)},
            configurable: true})""")
        page.locator('.faq-share').first.evaluate('(button)=>button.click()')
        page.wait_for_function('typeof window.finishStaleCopy==="function"')
        page.go_back(wait_until='domcontentloaded')
        state(page,'/')
        page.evaluate('window.finishStaleCopy()')
        page.wait_for_timeout(80)
        assert page.evaluate('location.pathname') == '/'
        # Separate gallery scope stays canonical hard navigation.
        visit(page, '/gallery/')
        assert page.evaluate('homeDocumentKey') != key
        # A non-home document must still load canonical home with its head font faces.
        begin(page, origin, '/docs/')
        old=page.evaluate('homeDocumentKey')
        visit(page,'/')
        assert page.evaluate('homeDocumentKey') != old
        assert page.evaluate(GEOMETRY)
        assert not errors, errors
        return {"width":width,"theme":theme,"reducedMotion":reduced,"roundTrips":12,
                "homeResources":mount, "releaseRequests":len(requests),"geometry":before}
    finally:
        context.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build',type=pathlib.Path)
    parser.add_argument('--engine',choices=['chromium','firefox','webkit'],default='chromium')
    parser.add_argument('--browser')
    parser.add_argument('--screenshots',type=pathlib.Path)
    args=parser.parse_args()
    if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
    origin='https://wawona.io'
    with sync_playwright() as p:
        opts={'executable_path':args.browser} if args.browser else {}
        if args.engine=='chromium':opts['args']=['--no-sandbox','--disable-dev-shm-usage']
        browser=getattr(p,args.engine).launch(**opts)
        results=[]
        try:
            for width in (390,1280):
                for theme in ('light','dark'):
                    for reduced in ('reduce','no-preference'):
                        row=scenario(browser,args,origin,width,theme,reduced)
                        results.append(row); print(json.dumps(row),flush=True)
            # Hold a real deferred script: the DOM is interactive, but the initial
            # route cache has not been seeded by DOMContentLoaded yet.
            early = browser.new_context(viewport={'width':390,'height':844})
            early.add_init_script("(" + INIT + ")()")
            pending_script = []
            fixture(early,args.build,[],parser_hold=pending_script)
            page = early.new_page()
            page.goto(origin+'/',wait_until='commit')
            page.wait_for_function("document.readyState==='interactive' && document.querySelector('#spa-main')")
            assert pending_script
            key = page.evaluate('homeDocumentKey')
            visit(page,'/docs/')
            assert page.evaluate('homeDocumentKey') != key, 'Early home click must use the canonical page'
            try: pending_script[0].abort()
            except Exception: pass
            early.close()
            context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
            fixture(context,args.build,[])
            page=context.new_page()
            page.goto(origin+'/',wait_until='domcontentloaded')
            assert page.locator('.lp-reveal').count()>=3
            for item in page.locator('.lp-reveal').all():
                assert item.evaluate("(e)=>getComputedStyle(e).opacity")== '1'
            page.locator('.site-nav a[href="/docs/"]').first.evaluate('(a)=>a.click()')
            page.wait_for_url('**/docs/')
            context.close()
        finally: browser.close()
    if args.screenshots:
        (args.screenshots/'home-routing.json').write_text(json.dumps(results,indent=2)+'\n')
    print(f'{args.engine}: {len(results)} profiles, {sum(r["roundTrips"] for r in results)} same-document roundtrips; native gallery/direct-home/no-JS fallback passed')
if __name__=='__main__':main()
