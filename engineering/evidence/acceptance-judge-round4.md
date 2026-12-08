# Independent acceptance judge (A18) — round 4

Implements nothing. Scores Alpha `dist/` after SEO/LQIP/typography/download rect pass.

## Hard laws

All previously passing laws still pass. Axe smoke: `seriousOrCritical: 0`, 35 shots. Canonical URLs per route verified (`/download/`, `/docs/`).

## Rubric

| Axis | Max | Score | Evidence |
|------|-----|-------|----------|
| Visual originality | 20 | 18 | originality-round3.md |
| Brand fidelity | 15 | 14 | Base32 + logo monument |
| Typography | 10 | 9 | ADR-008 IBM Plex loaded |
| Composition | 10 | 9 | LQIP hero/gallery |
| Accessibility | 15 | 15 | playwright report |
| Functional clarity | 10 | 9 | shortcodes + ranked search |
| Responsive | 5 | 5 | 320–1920 + watch/TV CSS |
| Performance | 5 | 4 | LQIP; fonts.bunny cost; no wasm ship |
| SEO / content | 5 | 5 | OG + atom + sitemap + 61 routes |
| Engineering | 5 | 5 | site-interact crate + xtask + laws |

**Total: 93 / 100**

## Decision

**REJECT cutover** (need ≥95). Preview branch remains the accepted engineering candidate.

### Path to 95+

1. Self-host subset IBM Plex (regain perf point) **or** accept bunny + raise originality via download markup rewrite.
2. Rewrite download survey chrome as Alpha-native HTML (not bridged Zola CSS).
3. Optional: emit `site_interact.wasm` when a wasm32 toolchain is available on the builder.
