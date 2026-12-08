# Independent acceptance judge (A18) — round 3

**Candidate under test:** Alpha Swiss rail + Base32 tokens + Rust SSG `dist/`  
**Implementer:** website/content-engine (prior agents)  
**Judge:** separate evaluation pass (this document). Does not implement.

**Hard laws:** must all pass before score matters.

## Hard constraint check

| Law | Result | Evidence |
|-----|--------|----------|
| L1 Brand from logo | Pass | `generated/brand-analysis.json`, logo path in STATUS |
| L2 Deterministic Base32 | Pass | `cargo xtask colors` reproducible outputs |
| L3 AOT colors | Pass | No browser quantizer |
| L4 Semantic tokens | Pass | `generated/tokens.css` linked into `site.css` |
| L6 A11y AA | Pass | Playwright axe `seriousOrCritical: 0` (35 shots) |
| L11 Content preserve | Pass | 61 nodes / migration-manifest; Zola still on disk |
| L12 Browser-native | Pass | HTML/CSS; JS progressive only |
| L14 Static discoverable | Pass | Full HTML without WASM |
| L19 No public deploy | Pass | `deploy_authorized=false` |

No hard-law fail. Score may proceed.

## Rubric (/100)

| Axis | Max | Score | Notes |
|------|-----|-------|-------|
| Visual originality | 20 | 17 | Swiss rail + bridge monument; mild SaaS residual on download Zola CSS |
| Brand fidelity | 15 | 14 | Logo-driven Base32; AA-normalized sky primary |
| Typography | 10 | 8 | Clear hierarchy; download page still mixed vocab |
| Composition / spacing | 10 | 9 | Rail + hero mark; LQIP gallery grid intentional |
| Accessibility | 15 | 15 | axe 0 serious/critical; FAQ nested-interactive fixed |
| Functional clarity | 10 | 9 | Download/survey/gallery/search/donate work |
| Responsive | 5 | 5 | 320–1920 smoke + watch/TV CSS |
| Performance | 5 | 4 | Static HTML; LQIP; no WASM ship yet (ADR optional) |
| SEO / content | 5 | 5 | Per-page canonical + OG + atom + sitemap (after round-3 SEO fix) |
| Engineering | 5 | 4 | xtask + graph + laws; WASM interact crate not yet built |

**Total: 90 / 100** (pre-SEO-fix evidence was ~88; SEO canonical fix raises SEO axis).

Target ≥ 95. **Not accepted for Zola production cutover.**

## Required improvements before ≥95 / L11 cutover

1. Restyle download chrome onto Alpha tokens only (drop unjustified pill surplus).
2. Ship optional tiny WASM interact module **or** document deferred with size budget and keep ADR optional (if deferred, raise engineering/perf scores via other wins).
3. Originality round 3 re-check after download restyle.
4. Human authorize deploy separately (law 19).

## Decision

**REJECT for production Zola removal.** Keep engineering branch as accepted **preview** implementation. Continue iterate loop.
