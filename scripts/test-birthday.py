#!/usr/bin/env python3
"""Annual birthday effect and mutually exclusive private preview."""
import argparse
import importlib.util
import json
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location("christmas_checks", Path(__file__).with_name("test-christmas.py"))
christmas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(christmas)
UTC = christmas.UTC
BIRTHDAY = ("/js/birthday.js", "/css/birthday.css")
SELECTORS = "#birthday-balloons, #birthday-toggle, #birthday-hat"

def hat_clearance(page):
    # The existing logo clips its glow. The transformed decoration must remain
    # fully within the same clip and below the visible donation banner.
    geometry = page.locator("#birthday-hat").evaluate("""hat => {
        const logo=hat.closest('.logo'), banner=document.querySelector('#donationBanner');
        const h=hat.getBoundingClientRect(), l=logo.getBoundingClientRect(),
              b=banner.getBoundingClientRect(), style=getComputedStyle(hat);
        return {top:h.top-l.top,right:l.right-h.right,bottom:l.bottom-h.bottom,
                left:h.left-l.left,banner:b.height>0?h.top-b.bottom:null,
                width:parseFloat(style.width),pointer:style.pointerEvents,
                overflow:getComputedStyle(logo).overflow,
                scrollWidth:document.documentElement.scrollWidth,viewport:innerWidth};
    }""")
    assert min(geometry[k] for k in ("top","right","bottom","left")) >= .5, geometry
    assert geometry["banner"] is None or geometry["banner"] >= 1, geometry
    assert geometry["width"] == (16 if page.viewport_size["width"] <= 400 else 18), geometry
    assert geometry["pointer"] == "none" and geometry["overflow"] == "hidden", geometry
    assert geometry["scrollWidth"] <= geometry["viewport"] + 1, geometry
    return geometry

def active(page, req, reduced=False):
    page.locator("#birthday-hat").wait_for(state="visible")
    balloons = page.locator("#birthday-balloons")
    assert page.locator(SELECTORS).count() == 3
    assert page.locator(christmas.SELECTORS).count() == 0
    assert page.locator("#birthday-hat").get_attribute("aria-hidden") == "true"
    assert balloons.get_attribute("aria-hidden") == "true"
    assert balloons.evaluate("e=>getComputedStyle(e).pointerEvents") == "none"
    assert all(x in req for x in BIRTHDAY)
    assert not any(x in req for x in christmas.SEASONAL)
    if reduced:
        assert not balloons.is_visible()
        assert not page.locator("#birthday-toggle").is_visible()
        assert balloons.evaluate("e=>e.getAnimations({subtree:true}).length") == 0
    else:
        assert balloons.evaluate("e=>e.getAnimations({subtree:true}).length") == (4 if page.viewport_size["width"] <= 500 else 6)
        assert page.locator("#birthday-toggle").get_attribute("aria-pressed") == "false"

def absent(page, req):
    assert page.locator(SELECTORS).count() == 0
    assert not any(x in BIRTHDAY for x in req)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--build", type=Path, default=Path("public"))
    p.add_argument("--preview-build", type=Path, required=True)
    p.add_argument("--engine", choices=("chromium","firefox","webkit"), required=True)
    p.add_argument("--screenshots", type=Path, required=True)
    p.add_argument("--browser")
    args = p.parse_args()
    args.build = args.build.resolve()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as pw:
        browser = getattr(pw,args.engine).launch(executable_path=args.browser)
        for width in (320,375,390,430,768,1280):
            for theme in ("light","dark"):
                ctx,page,req,err = christmas.start(browser,args,width,theme,"America/Los_Angeles",datetime(2026,11,14,18,tzinfo=UTC))
                absent(page,req); christmas.absent(page,req)
                geometry = page.evaluate(christmas.GEOMETRY)
                ctx.close()
                ctx,page,req,err = christmas.start(browser,args,width,theme,"America/Los_Angeles",datetime(2026,11,15,18,tzinfo=UTC))
                active(page,req)
                assert page.evaluate(christmas.GEOMETRY) == geometry
                assert page.locator(".lp-hero-actions a").first.evaluate("""e=>{let r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}""")
                balloons = page.locator("#birthday-balloons")
                moving = balloons.locator("i").first
                before = moving.evaluate("e=>getComputedStyle(e).transform")
                page.wait_for_function(
                    "before=>getComputedStyle(document.querySelector('#birthday-balloons i')).transform!==before",
                    arg=before, timeout=2000, polling=50,
                )
                page.wait_for_function('() => document.querySelector(".lp-hero-title").getAnimations().every(a=>a.playState==="finished")')
                shown=hat_clearance(page)
                page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}.png")
                page.locator("#donationBanner [data-donate-dismiss]").click()
                page.wait_for_function("document.querySelector('#donationBanner').getBoundingClientRect().height===0")
                page.wait_for_timeout(400)
                dismissed=hat_clearance(page)
                assert dismissed["banner"] is None
                page.evaluate("window.scrollTo(0,Math.min(500,document.documentElement.scrollHeight-innerHeight))")
                hat_clearance(page)
                page.evaluate("window.scrollTo(0,0)")
                # Responsive breakpoint changes must not reintroduce clipping.
                page.set_viewport_size({"width":430 if width <=400 else 375,"height":844})
                hat_clearance(page)
                page.set_viewport_size({"width":width,"height":844})
                hat_clearance(page)
                toggle = page.locator("#birthday-toggle")
                toggle.press("Enter")
                assert not balloons.is_visible()
                assert toggle.get_attribute("aria-pressed") == "true"
                toggle.click()
                assert balloons.is_visible()
                page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
                assert not balloons.is_visible()
                page.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
                assert balloons.is_visible()
                key = page.evaluate("window.birthdayDocumentKey=Math.random()")
                if page.locator(".mobile-menu-btn").is_visible():
                    page.locator(".mobile-menu-btn").click()
                    page.wait_for_timeout(450)
                    page.locator('.site-nav a[href="/docs/"]').first.click()
                else:
                    page.locator('.site-nav a[href="/docs/"]').first.click()
                page.wait_for_url("**/docs/")
                assert page.evaluate("birthdayDocumentKey")==key
                active(page,req)
                assert req.count(BIRTHDAY[0])==req.count(BIRTHDAY[1])==1
                page.go_back()
                assert page.evaluate("birthdayDocumentKey")==key
                assert not err,err
                results.append({"width":width,"theme":theme,"navigation":True,"hatClearanceShown":shown,"hatClearanceDismissed":dismissed})
                ctx.close()
        for zone,when,expected in (
            ("America/Los_Angeles",datetime(2026,11,15,1,tzinfo=UTC),False),
            ("Asia/Tokyo",datetime(2026,11,15,1,tzinfo=UTC),True),
            ("Pacific/Kiritimati",datetime(2027,11,14,10,tzinfo=UTC),True),
            ("UTC",datetime(2024,11,15,12,tzinfo=UTC),False),
            ("UTC",datetime(2026,11,16,12,tzinfo=UTC),False),
        ):
            ctx,page,req,err=christmas.start(browser,args,390,"dark",zone,when,reduced=True)
            if expected: active(page,req,reduced=True)
            else: absent(page,req)
            assert not err,err
            ctx.close()
        ctx,page,req,err=christmas.start(browser,args,390,"dark","UTC",datetime(2026,11,14,23,59,50,tzinfo=UTC))
        absent(page,req)
        page.clock.fast_forward(15000)
        active(page,req)
        page.clock.set_system_time(datetime(2026,11,15,23,59,50,tzinfo=UTC))
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.clock.fast_forward(15000)
        page.locator("#birthday-hat").wait_for(state="detached")
        assert not page.locator('link[href="/css/birthday.css"]').count()
        page.clock.set_system_time(datetime(2026,12,25,12,tzinfo=UTC))
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        christmas.active(page)
        assert page.locator(SELECTORS).count()==0
        assert not err,err
        ctx.close()
        ctx,page,req,err=christmas.start(browser,args,390,"dark","UTC",datetime(2026,12,25,12,tzinfo=UTC))
        page.goto(christmas.ORIGIN+"/?seasonal=birthday&preview=birthday")
        christmas.active(page); absent(page,req)
        ctx.close()
        args.build=args.preview_build.resolve()
        for when in (datetime(2026,12,25,12,tzinfo=UTC),datetime(2026,1,1,12,tzinfo=UTC)):
            ctx,page,req,err=christmas.start(browser,args,390,"dark","UTC",when)
            active(page,req)
            assert not err,err
            ctx.close()
        if args.engine == "chromium":
            ctx=browser.new_context(viewport={"width":430,"height":932}, device_scale_factor=3,
                                    is_mobile=True, has_touch=True, color_scheme="dark", timezone_id="UTC")
            req=[];christmas.fixture(ctx,args.build,req)
            page=ctx.new_page();page.clock.install(time=datetime(2026,12,25,12,tzinfo=UTC))
            page.goto(christmas.ORIGIN+"/", wait_until="load");active(page,req)
            before=hat_clearance(page)
            cdp=ctx.new_cdp_session(page)
            cdp.send("Emulation.setPageScaleFactor",{"pageScaleFactor":2.5})
            assert page.evaluate("visualViewport.scale")>=2.4
            scaled=hat_clearance(page)
            assert abs(scaled["top"]-before["top"])<.5
            page.screenshot(path=args.screenshots/"chromium-mobile-pinch-scale.png")
            cdp.send("Emulation.setPageScaleFactor",{"pageScaleFactor":1})
            assert page.evaluate("visualViewport.scale")==1
            ctx.close()
        browser.close()
    print(json.dumps({"engine":args.engine,"profiles":results,"civilTimeCases":5,"midnightEntryExit":True,"exclusivePreview":True},indent=2))

if __name__=="__main__":
    main()
