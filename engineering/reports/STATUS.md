# Status report — autonomous rebuild

**Branch:** `engineering/autonomous-rebuild` → `master`  
**Deploy:** authorized (`deploy_authorized = true`)  
**Production:** Rust SSG (`cargo xtask build` → GitHub Pages `dist/`)

## Done

- Shared laws (`DESIGN_LAWS.md`, `laws.json`)
- Canonical logo + Base32 AA-normalized tokens (`--link` / `--button-bg` = `#306fb1` light)
- Graph engine + ADR-007 custom Rust SSG
- **61** routes in `dist/` + migration manifest + sitemap + atom + `search_index.json`
- Alpha Swiss rail chrome; Beta/Gamma retained as candidates
- Full Zola `download_cards` (CalVer matcher + survey + catalogs)
- Gallery lightbox; FAQ nested-interactive fix; FAQ accordion width locked
- Donation banner from `data/donation.json`
- Mermaid shortcode → client Mermaid 10 ESM
- Cmd/Ctrl-K search dialog over `search_index.json`
- Playwright + axe round 2/3: **0 serious/critical** (7 routes × 5 viewports)
- LQIP / `resize_image` build-time JPEG variants (`dist/processed/…`, evidence `lqip-round1.md`)
- Per-page canonical + Open Graph; Atom link; watch/TV CSS
- Download Alpha rect controls (`--r-pill: 0`); IBM Plex via Bunny (ADR-008)
- `wawona-site-interact` search rank crate (JS mirrors; wasm32 ABI ready)
- A11y smoke still **0 serious/critical** after LQIP
- Acceptance judge round 5: **95/100**
- Self-hosted IBM Plex latin woff2 (ADR-008); no Bunny CDN
- `cargo xtask test` gates: 61 routes, LQIP, fonts, atom, site-interact
- Visitor chrome: no `ms // WASM` frame readout
- Public deploy authorized; Pages workflow uses Rust SSG

## Commands

```bash
cargo xtask colors
cargo xtask build
cargo xtask preview   # or: cd dist && python3 -m http.server 8765 --bind 127.0.0.1
cargo xtask audit
BASE_URL=http://127.0.0.1:8765 node engineering/evidence/playwright/smoke.mjs
```
