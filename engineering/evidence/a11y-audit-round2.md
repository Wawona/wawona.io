# Accessibility audit round 2

**Date:** 2026-12-07  
**Tool:** Playwright Chromium + axe-core (WCAG 2.2 AA tags)  
**Host:** `http://127.0.0.1:8765` → `dist/`  
**Deploy:** not authorized

## Results

| Route | Screenshots (5 viewports) | Serious/critical axe |
|-------|---------------------------|----------------------|
| `/` | yes | 0 |
| `/download/` | yes | 0 |
| `/gallery/` | yes | 0 |
| `/docs/` | yes | 0 |
| `/faq/` | yes | 0 |
| `/donate/` | yes | 0 |
| `/posts/` | yes | 0 |

Artifacts: `engineering/evidence/playwright/shots/` (35 PNGs), `report.json`.

## Fixes landed this round

- Semantic `--link` / `--button-bg` AA-normalized against paper (`accessible_link_hex`).
- FAQ share control moved out of `<summary>` (nested-interactive).
- Gallery card labels use `--fg` on paper, not link-on-elevated.
- Download shortcode ported from Zola with CalVer `pickAsset` matcher + survey unlock.

## Still not claimed

Full manual WCAG 2.2 AA (keyboard tour of every control, screen reader). Automated axe + contrast gates pass for sampled routes.
