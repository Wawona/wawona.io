#!/usr/bin/env python3
"""Matched native protocol table geometry, full evidence semantics and interaction."""
import argparse
import io
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit
from PIL import Image, ImageChops, ImageStat, ImageFilter
from playwright.sync_api import sync_playwright

ORIGIN = 'https://wawona.io'
PATH = '/compatibility/protocols/'


def fixture(context, build):
    def serve(route):
        url = urlsplit(route.request.url)
        file = (build / unquote(url.path).lstrip('/')).resolve()
        if url.netloc != 'wawona.io' or not file.is_relative_to(build):
            return route.abort()
        if file.is_dir():
            file /= 'index.html'
        if not file.is_file():
            return route.fulfill(status=404)
        return route.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0] or 'application/octet-stream')
    context.route('**/*', serve)


SEMANTICS = '''() => {
    const t=document.querySelector('.support-table-protocol');
    const normal=s=>s.replace(/\\s+/g,' ').trim();
    return {
      headers:[...t.tHead.rows[0].cells].map(c=>[c.scope,normal(c.innerText)]),
      rows:[...t.tBodies[0].rows].map(row=>[...row.cells].map(cell=>({
        id:cell.id, scope:cell.scope||null, text:normal(cell.innerText),
        links:[...cell.querySelectorAll('a')].map(a=>[a.getAttribute('href'),a.getAttribute('aria-label'),a.dataset.agentTarget,a.dataset.agentSubject]),
        evidence:[...cell.querySelectorAll('.support-dot')].map(s=>[s.getAttribute('title'),s.getAttribute('aria-label'),s.className,s.textContent])
      })))
    };
}'''
GEOMETRY = '''() => {
    const t=document.querySelector('.support-table-protocol'), s=t.closest('.support-scroll');
    return {width:t.offsetWidth,height:t.offsetHeight,scrollWidth:s.scrollWidth,
      cols:[...t.tHead.rows[0].cells].map(c=>c.getBoundingClientRect().width),
      rows:[...t.tBodies[0].rows].map(r=>r.getBoundingClientRect().height),
      overflow:document.documentElement.scrollWidth-innerWidth};
}'''


def capture(page, screenshot_dir, name):
    region=page.locator('.support-protocol-scroll')
    region.scroll_into_view_if_needed()
    page.wait_for_timeout(120)
    data=region.screenshot(animations='disabled')
    if screenshot_dir:
        (screenshot_dir/f'{name}.png').write_bytes(data)
    return Image.open(io.BytesIO(data)).convert('RGB')


def show_row(page, row_index, x):
    page.evaluate('''([i,x]) => {
      const s=document.querySelector('.support-protocol-scroll'),t=s.querySelector('table');
      s.scrollTop=t.tBodies[0].rows[i].offsetTop-t.tHead.offsetHeight;
      s.scrollLeft=x;
    }''',[row_index,x])
    page.wait_for_timeout(100)
    assert page.evaluate('''i=>{
      const s=document.querySelector('.support-protocol-scroll'),t=s.querySelector('table');
      const box=s.getBoundingClientRect();
      const th=t.tHead.rows[0].cells[0].getBoundingClientRect();
      const row=t.tBodies[0].rows[i].cells[0].getBoundingClientRect();
      return Math.abs(th.top-box.top)<=3 && Math.abs(row.left-box.left)<=3;
    }''',row_index), 'sticky row/column headers'


def run(args):
    builds={'before':args.before.resolve(),'after':args.after.resolve()}
    parsed=json.loads((builds['after']/'data/platform-support-v1.json').read_text())['historical']
    protocols=parsed['protocols'];targets=parsed['targets']
    rows=len(protocols);cols=len(targets)+2
    last=f"p-{targets[-1]['id']}-{protocols[-1]['id']}"
    if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
      browser=getattr(pw,args.engine).launch(executable_path=args.browser)
      try:
        for width in (320,390,768,1440,1780):
          for theme in ('dark','light'):
            measurements={};images={};semantics={}
            for side,build in builds.items():
              ctx=browser.new_context(viewport={'width':width,'height':844},color_scheme=theme,reduced_motion='reduce',
                  permissions=['clipboard-read','clipboard-write'] if args.engine=='chromium' else [])
              fixture(ctx,build);page=ctx.new_page();errors=[]
              page.on('pageerror',lambda e:errors.append(str(e)))
              page.goto(ORIGIN+PATH,wait_until='load');page.evaluate('document.fonts.ready')
              table=page.locator('.support-table-protocol')
              assert table.get_by_role('row').count()==rows+1
              assert table.get_by_role('columnheader').count()==cols
              assert table.get_by_role('rowheader').count()==rows
              assert table.get_by_role('cell').count()==rows*(cols-1)
              semantics[side]=page.evaluate(SEMANTICS)
              assert len(semantics[side]['rows'])==rows
              assert all(len(row)==cols for row in semantics[side]['rows'])
              measurements[side]=page.evaluate(GEOMETRY)
              assert measurements[side]['overflow']<=2
              label=f'{args.engine}-{width}-{theme}-{side}'
              if width in (390,1440):
                images[side]=[capture(page,args.screenshots,label+'-first')]
                show_row(page,60,500)
                images[side].append(capture(page,args.screenshots,label+'-middle'))
              # Browser find is supported in Chromium and Firefox. For engines
              # lacking the API, keep the real static text/selection checks.
              if side=='after':
                page.evaluate('window.getSelection().removeAllRanges()')
                find=page.evaluate('''s=>typeof window.find==='function'?window.find(s,false,false,true):null''',protocols[-1]['id'])
                assert find is not False, 'browser find missed last interface'
                # Selection remains real text, not a CSS generated string.
                cell=page.locator('#'+last)
                text=cell.locator('.support-protocol-cell').inner_text()
                selection=cell.locator('.support-protocol-cell').evaluate('''e=>{const r=document.createRange();r.selectNodeContents(e);const s=getSelection();s.removeAllRanges();s.addRange(r);return s.toString()}''')
                assert all(part in selection for part in text.split() if part not in ('?',)),(text,selection)
                assert cell.get_by_role('link').first.get_attribute('aria-label')==f"{targets[-1]['label']} {protocols[-1]['id']}: select engineering task"
                link=cell.locator('a[data-agent-select]');link.focus();link.press('Enter')
                panel=page.locator('.support-agent-panel')
                page.wait_for_function("document.querySelector('[data-agent-status]').textContent==='Task ready.'")
                assert panel.locator('h3').inner_text()==protocols[-1]['id']
                payload=panel.locator('textarea').input_value()
                assert f'{targets[-1]["id"]} / protocol:{protocols[-1]["id"]}' in payload and f'#{last}' in payload
                if args.engine=='chromium':
                    panel.locator('[data-agent-copy]').click()
                    page.wait_for_function("document.querySelector('[data-agent-status]').textContent==='Task copied.'")
                    assert page.evaluate('navigator.clipboard.readText()')==payload
                # Failure path exercises real selectable complete task text in every engine.
                page.evaluate("Object.defineProperty(navigator.clipboard,'writeText',{value:()=>Promise.reject(new Error('fixture denied')), configurable:true})")
                panel.locator('[data-agent-copy]').click()
                page.wait_for_function("document.querySelector('[data-agent-status]').textContent==='Select and copy the task.'")
                assert panel.locator('textarea').evaluate('e=>e.selectionEnd-e.selectionStart===e.value.length')
                page.keyboard.press('Escape');assert panel.is_hidden()
                assert page.evaluate('document.activeElement.parentElement.id')==last
              assert not errors,errors
              ctx.close()
            assert semantics['before']==semantics['after'], 'real cell text, links, scopes or evidence labels changed'
            a,b=measurements['before'],measurements['after']
            assert abs(a['width']-b['width'])<=2 and abs(a['scrollWidth']-b['scrollWidth'])<=2,(a,b)
            assert abs(a['height']-b['height'])<=max(4,a['height']*.002),(a['height'],b['height'])
            assert max(abs(x-y) for x,y in zip(a['cols'],b['cols']))<1
            assert max(abs(x-y) for x,y in zip(a['rows'],b['rows']))<.5
            differences=[]
            if images:
              for x,y in zip(images['before'],images['after']):
                assert x.size==y.size,(x.size,y.size)
                # The line boxes have fractional heights. Thin text/border
                # antialias differences accumulate in long rows; bound raw error
                # and one-pixel low-pass structural error, independently of the
                # strict per-row and full-table geometry assertions above.
                raw=max(ImageStat.Stat(ImageChops.difference(x,y)).mean)
                blurred=max(ImageStat.Stat(ImageChops.difference(
                    x.filter(ImageFilter.GaussianBlur(1)),y.filter(ImageFilter.GaussianBlur(1)))).mean)
                assert raw<=6 and blurred<=2.5, (raw,blurred)
                differences.append({'raw':round(raw,3),'blurred':round(blurred,3)})
            print(args.engine,width,theme,'height',a['height'],b['height'],'screenshot MAE',differences,'PASS',flush=True)
        # Native HTML, all rows, anchors and real text remain without scripts.
        ctx=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
        fixture(ctx,builds['after']);page=ctx.new_page();page.goto(ORIGIN+PATH+'#'+last)
        assert page.locator('.support-table-protocol tbody tr').count()==rows
        assert page.locator('#'+last).count()==1
        assert protocols[-1]['id'] in page.locator('.support-table-protocol tbody tr').last.inner_text()
        assert page.evaluate('''id=>{const e=document.getElementById(id),r=e.getBoundingClientRect(),s=e.closest('.support-scroll').getBoundingClientRect();return r.top<s.bottom && r.bottom>s.top && r.left<s.right && r.right>s.left}''',last)
        ctx.close()
        print(args.engine,'no-script complete native table and deep anchor PASS')
      finally:browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before',type=Path,required=True);parser.add_argument('--after',type=Path,required=True)
    parser.add_argument('--engine',choices=['chromium','firefox','webkit'],default='chromium')
    parser.add_argument('--browser');parser.add_argument('--screenshots',type=Path)
    run(parser.parse_args())
