from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlparse
import mimetypes,json
import argparse
parser=argparse.ArgumentParser(description='Test the generated static support atlas in Chromium. Requires Python Playwright.')
parser.add_argument('--built-dir',type=Path,default=Path('public'))
parser.add_argument('--browser',default=None,help='Path to an installed Chromium executable')
args=parser.parse_args()
ROOT=args.built_dir.resolve()
atlas=json.loads((ROOT/'data/platform-support-v1.json').read_text())
targets=len(atlas['historical']['targets'])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=args.browser,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
 for w,h in [(320,640),(390,844),(768,1024),(1440,1000),(1780,900)]:
  ctx=b.new_context(viewport={'width':w,'height':h},permissions=['clipboard-read','clipboard-write'],has_touch=w<768,is_mobile=w<768)
  page=ctx.new_page(); requests=[]
  def route(r):
   u=urlparse(r.request.url);requests.append(u.path)
   if u.hostname!='wawona.io':return r.abort()
   f=ROOT/u.path.lstrip('/')
   if f.is_dir():f=f/'index.html'
   if f.is_file():return r.fulfill(path=str(f),content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream')
   return r.fulfill(status=404,body='not found')
  page.route('**/*',route)
  page.goto('https://wawona.io/compatibility/',wait_until='domcontentloaded')
  page.wait_for_selector('.support-tile')
  assert page.locator('nav a[href="/support/"],nav a[href="/compatibility/"]').count()==0
  if w<768:
   page.locator('.mobile-menu-btn').click()
   page.locator('#site-right-nav a[href="/docs/"]').wait_for(state="visible")
   assert page.locator('#site-right-nav a[href="/compatibility/"]').count()==0
   page.wait_for_timeout(450) # existing hamburger interlock
   page.locator('.mobile-menu-btn').click()
   page.wait_for_function("!document.querySelector('.site-top').classList.contains('nav-menu-open')")
  assert '/data/platform-support-v1.json' not in requests
  assert page.locator('.support-tile').count()==targets
  assert page.locator('#tile-external_display').inner_text().find('Cross-platform output capability')>=0
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('#tile-linux').tap() if w<768 else page.locator('#tile-linux').click()
  page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Task ready.'")
  panel=page.locator('.support-agent-panel')
  assert panel.is_visible()
  assert panel.locator('h3').inner_text()=='Linux next steps'
  assert panel.locator('[data-agent-proof]').inner_text()=='North Star proof: Not yet recorded'
  assert not panel.locator('[data-agent-raw]').get_attribute('open')
  assert panel.locator('textarea').is_hidden()
  assert panel.locator('[data-agent-summary]').inner_text()
  assert atlas['historical']['work']['linux']['next'] in panel.locator('[data-agent-next]').inner_text()
  payload=panel.locator('textarea').input_value()
  assert 'linux / platform' in payload and 'https://wawona.io/compatibility/#target-linux' in payload and 'unknown; no device-specific ledger record' in payload
  if w<560:
   assert panel.bounding_box()['height']<=h*.5+2, panel.bounding_box()
  if w in (390,1440):
   panel.locator('[data-agent-copy]').click()
   page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Task copied.'")
   assert page.evaluate('navigator.clipboard.readText()')==payload
  page.screenshot(path=f'/tmp/wawona-clarity-{w}.png')
  page.keyboard.press('Escape')
  assert panel.is_hidden()
  assert page.evaluate('document.activeElement.id')=='tile-linux'
  page.locator('#tile-external_display').click()
  page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Task ready.'")
  assert panel.locator('[data-agent-profiles]').is_visible()
  assert 'Android 16 QPR3' in panel.locator('textarea').input_value()
  assert 'iPhone' in panel.locator('textarea').input_value()
  # Clipboard failure opens a selectable real prompt, not a blank form.
  page.evaluate("Object.defineProperty(navigator.clipboard,'writeText',{value:()=>Promise.reject(new Error('denied')), configurable:true})")
  panel.locator('[data-agent-copy]').click()
  page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Select and copy the task.'")
  assert panel.locator('textarea').is_visible()
  assert page.evaluate("document.querySelector('#support-agent-payload').selectionEnd>0")
  panel.locator('[data-agent-close]').click()
  for target in ('iphone_duo','android_foldables','android_xr'):
   tile=page.locator('#tile-'+target)
   assert 'Planned target' in tile.inner_text()
   tile.click()
   page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Task ready.'")
   assert 'Not yet recorded' in panel.locator('[data-agent-proof]').inner_text()
   assert 'unknown; no device-specific ledger record' in panel.locator('textarea').input_value()
   assert '#target-'+target in panel.locator('textarea').input_value()
   panel.locator('[data-agent-close]').click()
  page.goto('about:blank')
  page.goto('https://wawona.io/compatibility/protocols/',wait_until='domcontentloaded')
  assert page.locator('.support-table tbody tr').count()==158
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('#p-windows-zwp_linux_dmabuf_v1 a[data-agent-select]').click()
  page.wait_for_function("document.querySelector('[data-agent-status]').textContent === 'Task ready.'")
  assert panel.locator('h3').inner_text()=='zwp_linux_dmabuf_v1'
  assert 'Map' not in panel.locator('h3').inner_text() # precise protocol title
  assert 'https://wawona.io/compatibility/protocols/#p-windows-zwp_linux_dmabuf_v1' in panel.locator('textarea').input_value()
  for old,new,fragment in (('/support/','/compatibility/','target-linux'),('/support/protocols/','/compatibility/protocols/','p-windows-zwp_linux_dmabuf_v1')):
   page.goto('https://wawona.io'+old+'?source=old#'+fragment,wait_until='domcontentloaded')
   page.wait_for_url('https://wawona.io'+new+'?source=old#'+fragment,wait_until='domcontentloaded')
   assert page.locator('#'+fragment).count()==1
  page.goto('https://wawona.io/',wait_until='domcontentloaded')
  assert page.locator('.lp-hero-links a[href="/compatibility/"]').count()==1
  page.goto('https://wawona.io/docs/',wait_until='domcontentloaded')
  assert page.locator('.docs-intro a[href="/compatibility/"]').count()==1
  print(w,'responsive inspector, planned profiles, deep link, focus restore, copy and fallback OK',flush=True)
  ctx.close()
 b.close()
