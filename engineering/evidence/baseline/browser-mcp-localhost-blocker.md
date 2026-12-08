# Blocker: Cursor browser MCP cannot reach local preview

**Observed:** `browser_navigate` to `http://127.0.0.1:8765|8766` → `chrome-error://chromewebdata/` (black frame).  
**Local curl:** HTTP 200 for the same URLs.  
**Impact:** Cannot capture Playwright-quality screenshots via IDE browser for this host loop.  
**Mitigation:** Use host Playwright after `npx playwright install`, or Appium/CI; do not claim screenshot evidence without files under `engineering/evidence/`.
