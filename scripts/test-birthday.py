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
    args = p.parse_args()
    args.build = args.build.resolve()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as pw:
        browser = getattr(pw,args.engine).launch()
        for width in (320,390,1280):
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
                page.wait_for_timeout(250)
                assert moving.evaluate("e=>getComputedStyle(e).transform") != before
                page.wait_for_function('() => document.querySelector(".lp-hero-title").getAnimations().every(a=>a.playState==="finished")')
                page.screenshot(path=args.screenshots/f"{args.engine}-{width}-{theme}.png")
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
                if width < 500:
                    page.locator(".mobile-menu-btn").tap()
                    page.wait_for_timeout(450)
                    page.locator('.site-nav a[href="/docs/"]').first.tap()
                else:
                    page.locator('.site-nav a[href="/docs/"]').first.click()
                page.wait_for_url("**/docs/")
                assert page.evaluate("birthdayDocumentKey")==key
                active(page,req)
                assert req.count(BIRTHDAY[0])==req.count(BIRTHDAY[1])==1
                page.go_back()
                assert page.evaluate("birthdayDocumentKey")==key
                assert not err,err
                results.append({"width":width,"theme":theme,"navigation":True})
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
        browser.close()
    print(json.dumps({"engine":args.engine,"profiles":results,"civilTimeCases":5,"midnightEntryExit":True,"exclusivePreview":True},indent=2))

if __name__=="__main__":
    main()
