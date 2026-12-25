import argparse, asyncio, json, os, pathlib, statistics, functools, time
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse
from playwright.async_api import async_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def end_headers(self):
  self.send_header('Cache-Control','no-cache')
  super().end_headers()
parser = argparse.ArgumentParser(description="Cold asset A/B: external font responses replayed with equal fixed 120 ms delay; all other third-party traffic blocked.")
parser.add_argument("--before", type=pathlib.Path, required=True, help="Zola build with --base-url http://127.0.0.1:8775")
parser.add_argument("--after", type=pathlib.Path, required=True, help="Zola build with --base-url http://127.0.0.1:8776")
parser.add_argument("--browser", help="Optional Chromium binary")
parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path("cold-assets-report.json"))
parser.add_argument("--screenshots", type=pathlib.Path)
parser.add_argument("--runs", type=int, default=5)
args = parser.parse_args()
if args.screenshots:
 args.screenshots.mkdir(parents=True, exist_ok=True)
for port,root in [(8775,args.before),(8776,args.after)]:
 s=ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Quiet,directory=root));Thread(target=s.serve_forever,daemon=True).start()
font_root=args.after / 'fonts/vendor'
css=(pathlib.Path(__file__).parent / 'fixtures/google-fonts-baseline.css').read_bytes()
async def trial(browser, variant, path, delay, capture=None, engine='chromium', mobile=True):
 context=await browser.new_context(viewport={'width':390 if mobile else 1280,'height':844},device_scale_factor=3 if mobile else 1,has_touch=mobile,is_mobile=mobile and engine!='firefox',color_scheme='light',reduced_motion='reduce',service_workers='block')
 requests=[]; errors=[]; page=await context.new_page()
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:requests.append(r.url))
 async def route(r):
  u=urlparse(r.request.url)
  if u.hostname=='fonts.googleapis.com':
   await asyncio.sleep(delay)
   await r.fulfill(body=css,content_type='text/css',headers={'Access-Control-Allow-Origin':'*'})
  elif u.hostname=='fonts.gstatic.com':
   await asyncio.sleep(delay)
   await r.fulfill(body=(font_root/pathlib.Path(u.path).name).read_bytes(),content_type='font/woff2',headers={'Access-Control-Allow-Origin':'*'})
  elif u.hostname not in ('127.0.0.1','localhost'):
   await r.abort()
  else: await r.continue_()
 await context.route('**/*',route)
 await context.add_init_script('''window.__perf = {}; try{new PerformanceObserver(l=>{for(let e of l.getEntries())window.__perf.lcp=e.startTime}).observe({type:"largest-contentful-paint",buffered:true})}catch{};try{new PerformanceObserver(l=>{for(let e of l.getEntries())if(!e.hadRecentInput)window.__perf.cls=(window.__perf.cls||0)+e.value}).observe({type:"layout-shift",buffered:true})}catch{}''')
 if engine=='chromium':
  cdp=await context.new_cdp_session(page);await cdp.send('Network.enable');await cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':2000000,'uploadThroughput':1000000});await cdp.send('Emulation.setCPUThrottlingRate',{'rate':2})
 try:
  start=time.monotonic();resp=await page.goto(f"http://127.0.0.1:{8775 if variant=='before' else 8776}{path}",wait_until='domcontentloaded',timeout=30000)
  await page.locator('#spa-main').wait_for(state='visible',timeout=10000)
  await page.evaluate('''() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))''');ready=(time.monotonic()-start)*1000
  await page.evaluate('document.fonts.ready'); await page.wait_for_timeout(450)
  metrics=await page.evaluate('''() => ({lcp:__perf.lcp,cls:__perf.cls||0,fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime, dcl:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd, loadedFonts:[...document.fonts].filter(f=>f.status==='loaded').map(f=>[f.family,f.style,f.weight]),fontcheck:document.fonts.check('16px Inter'),resources:performance.getEntriesByType('resource').map(r=>[r.name,r.transferSize,r.duration]), hero:document.querySelector('#spa-main h1')?.getBoundingClientRect().toJSON()})''')
  assert resp.status==200 and metrics['fontcheck'] and not errors,(resp.status,metrics['fontcheck'],errors)
  if capture: await page.screenshot(path=capture,animations='disabled')
  return {'ready_ms':round(ready,1),'requests':len(requests),'font_origins':len([u for u in requests if 'fonts.googleapis' in u or 'fonts.gstatic' in u]),**metrics,'errors':errors}
 finally: await context.close()
async def main():
 async with async_playwright() as p:
  results=[]
  engines=['chromium','webkit']
  for name in engines:
   opts={'executable_path':args.browser,'args':['--no-sandbox','--disable-dev-shm-usage']} if name=='chromium' else ({'firefox_user_prefs':{'gfx.webrender.software':True,'gfx.webrender.software.opengl':False}} if name=='firefox' else {})
   try: b=await getattr(p,name).launch(timeout=25000,**opts)
   except Exception as e: raise RuntimeError(f'{name} launch failed') from e
   print(name,b.version,flush=True)
   try:
    for path in ['/', '/docs/', '/gallery/']:
     for mobile in ([True]):
      for i in range(args.runs if name=='chromium' else 1):
       for variant in (['before','after'] if i%2==0 else ['after','before']):
        try:
         cap=str(args.screenshots/f'{name}-{path.strip("/").replace("/","-") or "home"}-{variant}-{mobile}.png') if i==0 and args.screenshots else None
         r=await trial(b,variant,path,.12,cap,name,mobile)
         results.append({'engine':name,'version':b.version,'path':path,'mobile':mobile,'variant':variant,**r})
         print(name,path,mobile,i,variant,'ready',r['ready_ms'],'fcp',r['fcp'],'lcp',r.get('lcp'),'fonts',r['font_origins'],r['loadedFonts'],flush=True)
         args.output.write_text(json.dumps(results,indent=2))
        except Exception as e: raise RuntimeError(f'{name} {path} {variant} failed') from e
   finally: await b.close()
asyncio.run(main())
