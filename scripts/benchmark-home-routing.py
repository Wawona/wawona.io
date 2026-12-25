import argparse, asyncio,json,pathlib,statistics,functools,time
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.async_api import async_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def end_headers(self):self.send_header('Cache-Control','public, max-age=300');super().end_headers()
parser=argparse.ArgumentParser(description="Matched homepage route activations, Chromium at 2x CPU, 40ms emulated request latency, 2MB/s")
parser.add_argument('--before', type=pathlib.Path, required=True, help="Build with --base-url http://127.0.0.1:8785")
parser.add_argument('--after', type=pathlib.Path, required=True, help="Build with --base-url http://127.0.0.1:8786")
parser.add_argument('--browser')
parser.add_argument('--runs', type=int, default=5)
parser.add_argument('--output', type=pathlib.Path, required=True)
parser.add_argument('--skip-cold', action='store_true')
parser.add_argument('--skip-warm', action='store_true')
parser.add_argument('--cold-modes', choices=('touch','hover','keyboard'), nargs='+', default=['touch','hover','keyboard'])
parser.add_argument('--cold-paths', choices=('/docs/','/faq/'), nargs='+', default=['/docs/','/faq/'])
parser.add_argument('--warm-widths', type=int, nargs='+', default=[390,1280])
args=parser.parse_args()
for port,root in [(8785,args.before),(8786,args.after)]:
 s=ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Quiet,directory=root));Thread(target=s.serve_forever,daemon=True).start()
js="""window.__key=Math.random();window.__ready=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));"""
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path=args.browser,args=['--no-sandbox','--disable-dev-shm-usage'],ignore_default_args=['--disable-back-forward-cache'])
  results=[]
  for mode in (() if args.skip_cold else args.cold_modes):
   for path in args.cold_paths:
    for i in range(args.runs):
     for variant in (('base','after') if i%2==0 else ('after','base')):
      port=8785 if variant=='base' else 8786; width=390 if mode=='touch' else 1280
      c=await b.new_context(viewport={'width':width,'height':844},device_scale_factor=1,has_touch=mode=='touch',is_mobile=mode=='touch',reduced_motion='reduce',service_workers='block')
      await c.add_init_script(js); page=await c.new_page();req=[];errors=[]
      page.on('request',lambda r:req.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
      ses=await c.new_cdp_session(page);await ses.send('Network.enable')
      await ses.send('Network.setBlockedURLs',{'urls':['https://api.github.com/*','https://github.com/*']});await ses.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':2000000,'uploadThroughput':1000000});await ses.send('Emulation.setCPUThrottlingRate',{'rate':2})
      try:
       await page.goto(f'http://127.0.0.1:{port}/',wait_until='domcontentloaded',timeout=60000);await page.evaluate('document.fonts.ready');await page.evaluate('__ready()')
       if mode=='touch':
        await page.locator('.mobile-menu-btn').tap();await page.wait_for_timeout(500)
       link=page.locator(f'.site-nav a[href="{path}"]').first;before=await page.evaluate('__key')
       if mode=='hover':await link.hover();await page.wait_for_timeout(180)
       elif mode=='keyboard':await link.focus();await page.wait_for_timeout(180)
       n=len(req);t=time.monotonic()
       if mode=='touch':await link.tap(no_wait_after=True)
       elif mode=='keyboard':await link.press('Enter',no_wait_after=True)
       else:await link.click(no_wait_after=True)
       await page.wait_for_url(f'http://127.0.0.1:{port}{path}',wait_until='domcontentloaded')
       await page.wait_for_function('!document.querySelector(".lp-hero")&&!document.querySelector("#spa-main").hasAttribute("aria-busy")')
       await page.evaluate('__ready()')
       row={'case':'cold','mode':mode,'path':path,'variant':variant,'iteration':i,'ms':round((time.monotonic()-t)*1000,1),'requests':len(req)-n,'same_doc':await page.evaluate('__key')==before}
       assert not errors,errors;results.append(row);print(row,flush=True);args.output.write_text(json.dumps(results,indent=2))
      finally:await c.close()
  # Retain the same document for the repeated route loop, allow Chromium
  # back/forward cache, and record real DOM/listener and heap counts after GC.
  for width in (() if args.skip_warm else args.warm_widths):
   for variant in ('base','after'):
    port=8785 if variant=='base' else 8786
    c=await b.new_context(viewport={'width':width,'height':844},device_scale_factor=1,reduced_motion='reduce',service_workers='block')
    await c.add_init_script(js);page=await c.new_page();req=[];errors=[]
    page.on('request',lambda r:req.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
    ses=await c.new_cdp_session(page);await ses.send('Network.enable')
    await ses.send('Network.setBlockedURLs',{'urls':['https://api.github.com/*','https://github.com/*']})
    await ses.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':2000000,'uploadThroughput':1000000})
    await ses.send('Emulation.setCPUThrottlingRate',{'rate':2})
    async def count():
     await ses.send('HeapProfiler.collectGarbage')
     return {**await ses.send('Memory.getDOMCounters'),**await ses.send('Runtime.getHeapUsage')}
    try:
     await page.goto(f'http://127.0.0.1:{port}/',wait_until='domcontentloaded',timeout=60000)
     await page.evaluate('document.fonts.ready'); await page.evaluate('__ready()')
     initial=await count()
     for i in range(args.runs*4):
      target=('/docs/','/faq/')[i%2]
      for direction in ('out','back'):
       path=target if direction=='out' else '/'
       previous=await page.evaluate('__key'); n=len(req);t=time.monotonic()
       if direction=='out': await page.locator(f'.site-nav a[href="{target}"]').first.evaluate('(a)=>a.click()')
       else: await page.go_back(wait_until='domcontentloaded')
       await page.wait_for_url(f'http://127.0.0.1:{port}{path}',wait_until='domcontentloaded')
       await page.wait_for_function('path=>location.pathname===path&&Boolean(document.querySelector(".lp-hero"))===(path==="/")&&!document.querySelector("#spa-main").hasAttribute("aria-busy")',arg=path)
       await page.evaluate('__ready()')
       row={'case':'warm','width':width,'path':target,'direction':direction,'variant':variant,'iteration':i,'ms':round((time.monotonic()-t)*1000,1),'requests':len(req)-n,'same_doc':await page.evaluate('__key')==previous}
       if direction=='back':
        await page.wait_for_timeout(220)
        row['memory']=await count()
        row['initialMemory']=initial
       assert not errors,errors
       results.append(row);print(row,flush=True);args.output.write_text(json.dumps(results,indent=2))
    finally:await c.close()
  await b.close()
asyncio.run(main())
