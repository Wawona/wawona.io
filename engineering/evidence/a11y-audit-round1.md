# Accessibility audit round 1

**Date:** 2026-12-07  
**Scope:** generated Base32 + Alpha SSG `dist/`  
**Deploy:** not authorized

## Machine-verifiable

| Check | Result |
|-------|--------|
| Light `base07` on `base00` | **14.66:1** (AA normal pass) via `cargo xtask audit` |
| Dark `base07` on `base00` | **15.11:1** (AA normal pass) |
| Skip link present | Yes on sample pages |
| `<main id="main">` | Yes |
| Gallery grid `role="list"` | Yes |
| Lightbox `<dialog>` | Yes on gallery pages |
| Images `alt` | Logo + gallery shots have alt |
| `prefers-reduced-motion` | CSS rule in Alpha shell |

## Not yet proven (blockers)

| Check | Status |
|-------|--------|
| axe-core full crawl | Pending Playwright browser install |
| Keyboard-only nav of survey/lightbox | Manual/Playwright pending |
| IDE browser screenshots | Blocked: MCP cannot reach localhost |
| Target size 44px all controls | Partial (CTA OK; rail links need measure) |
| Full WCAG 2.2 AA claim | **Not claimed** |

## Verdict

Hard gate L06 partially satisfied for primary text pairs. Candidate **not** production-accepted for a11y until axe + interaction evidence land.
