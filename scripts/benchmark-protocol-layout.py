#!/usr/bin/env python3
"""Paired Chromium native table rendering benchmark; offline fixtures, no field claim."""
import argparse
import gzip
import json
import math
import mimetypes
import statistics
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright

ORIGIN='https://wawona.io'
SOURCE='/compatibility/'
DEST='/compatibility/protocols/'
INIT='''() => {
  window.metrics={cls:0,long:[]};
  try {
    new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.metrics.cls+=e.value}).observe({type:'layout-shift',buffered:true});
    new PerformanceObserver(l=>window.metrics.long.push(...l.getEntries().map(e=>({start:e.startTime,dur:e.duration})))).observe({type:'longtask',buffered:true});
  }catch{}
}'''
MEASURE='''target=>{
  window.nav=null;
  document.addEventListener('click',()=>{
    const start=performance.now();const o=new MutationObserver(()=>{
      if(location.href!==target)return;
      o.disconnect();window.nav={start,commit:performance.now()-start};
      requestAnimationFrame(()=>{window.nav.frame=performance.now()-start;
        requestAnimationFrame(()=>window.nav.after=performance.now()-start);});
    });o.observe(document.querySelector('#spa-main'),{childList:true,subtree:true});
  },{capture:true,once:true});
}'''


def sample(browser,build,mode,rtt):
    expected_rows=len(json.loads((build/'data/platform-support-v1.json').read_text())['historical']['protocols'])
    mobile=mode=='touch'
    ctx=browser.new_context(viewport={'width':390 if mobile else 1440,'height':844},has_touch=mobile,is_mobile=mobile,color_scheme='dark')
    ctx.add_init_script('('+INIT+')()')
    page=ctx.new_page();requests=[];errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    cdp=ctx.new_cdp_session(page);cdp.send('Performance.enable')
    def metrics():
        return {m['name']:m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
    def cpu(a,b):
        return {k:round((b[k]-a[k])*1000,2) for k in ('TaskDuration','ScriptDuration','LayoutDuration','RecalcStyleDuration')}
    def serve(route):
        url=urlsplit(route.request.url);file=(build/unquote(url.path).lstrip('/')).resolve()
        if url.netloc!='wawona.io' or not file.is_relative_to(build):return route.abort()
        if file.is_dir():file/='index.html'
        if not file.is_file():return route.fulfill(status=404)
        data=file.read_bytes();requests.append((url.path,route.request.resource_type,len(data)))
        if route.request.resource_type=='fetch' and url.path==DEST:time.sleep(rtt/1000)
        return route.fulfill(body=data,content_type=mimetypes.guess_type(file)[0] or 'application/octet-stream')
    ctx.route('**/*',serve)
    try:
        initial=metrics();page.goto(ORIGIN+DEST,wait_until='load');page.evaluate('document.fonts.ready');page.wait_for_timeout(150)
        final=metrics();cold=page.evaluate('''() => ({
          fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
          tbt:window.metrics.long.reduce((s,e)=>s+Math.max(0,e.dur-50),0),cls:window.metrics.cls,
          nodes:document.querySelectorAll('*').length,rows:document.querySelectorAll('.support-table-protocol tbody tr').length})''')
        cold.update(cpu(initial,final));cold['heap_bytes']=final['JSHeapUsedSize'];cold['fixture_bytes']=sum(x[2] for x in requests);cold['requests']=len(requests)
        assert cold['rows']==expected_rows
        page.goto(ORIGIN+SOURCE,wait_until='load');page.evaluate('document.fonts.ready');page.wait_for_timeout(150)
        def click():
            link=page.locator('a[href="/compatibility/protocols/"]').first;link.scroll_into_view_if_needed()
            if mode=='pointer':link.hover();page.wait_for_timeout(250)
            elif mode=='keyboard':link.focus();page.wait_for_timeout(250)
            page.evaluate(MEASURE,ORIGIN+DEST);before=len(requests);initial=metrics()
            if mode=='touch':link.tap()
            elif mode=='keyboard':link.press('Enter')
            else:link.click()
            page.wait_for_url(ORIGIN+DEST);page.wait_for_function('window.nav?.after!=null');page.wait_for_timeout(100);final=metrics()
            nav=page.evaluate('''() => ({...window.nav,tbt:window.metrics.long.filter(e=>e.start>=window.nav.start).reduce((s,e)=>s+Math.max(0,e.dur-50),0),cls:window.metrics.cls})''')
            nav.update(cpu(initial,final));nav['heap_bytes']=final['JSHeapUsedSize'];nav['requests']=len(requests)-before;nav['fixture_bytes']=sum(x[2] for x in requests[before:])
            assert page.locator('.support-table-protocol tbody tr').count()==expected_rows
            return nav
        first=click();page.go_back();page.wait_for_url(ORIGIN+SOURCE);warm=click()
        assert not errors,errors
        return {'cold':cold,'first':first,'warm':warm}
    finally:ctx.close()


def stats(rows):
    out={}
    for phase in rows[0]:
        out[phase]={}
        for key in rows[0][phase]:
            if key=='start':continue
            a=sorted(r[phase][key] for r in rows if r[phase][key] is not None)
            if a:out[phase][key]={'median':round(statistics.median(a),2),'p95':round(a[math.ceil(.95*len(a))-1],2)}
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True)
    p.add_argument('--browser');p.add_argument('--runs',type=int,default=5);p.add_argument('--rtt-ms',type=int,default=100);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();builds={v:getattr(args,v).resolve() for v in ('before','after')}
    with sync_playwright() as pw:
      browser=pw.chromium.launch(executable_path=args.browser)
      try:
        report={'browser':browser.version,'simulated_route_rtt_ms':args.rtt_ms,'html':{},'cases':[]}
        for side,build in builds.items():
          data=(build/DEST.strip('/')/'index.html').read_bytes();report['html'][side]={'raw':len(data),'gzip_estimate':len(gzip.compress(data))}
        for mode in ('touch','pointer','keyboard'):
          rows={v:[] for v in builds}
          for i in range(args.runs):
            for v in (list(rows) if i%2==0 else list(rows)[::-1]):rows[v].append(sample(browser,builds[v],mode,args.rtt_ms))
          results={v:stats(r) for v,r in rows.items()};report['cases'].append({'mode':mode,'raw':rows,'stats':results})
          args.output.write_text(json.dumps(report,indent=2)+'\n');print(mode,json.dumps(results),flush=True)
      finally:browser.close()


if __name__=='__main__':main()
