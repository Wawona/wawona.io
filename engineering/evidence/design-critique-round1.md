# Design critique round 1 (A11 + A18)

**Date:** 2026-12-07  
**Judge ≠ implementers:** briefs by A04/A05/A06; critique by A11/A18.  
**Tokens:** sky `#3c7bbe`, warm `#bd7d57`, cool `#50b4ff` (post cool-orb fix), ground `#f5f9fe`, ink `#1c252f`.

## Hard constraints (all candidates)

| Law | Alpha | Beta | Gamma |
|-----|-------|------|-------|
| Brand from logo | Pass (tokens cited) | Pass | Pass |
| Semantic tokens | Pass | Pass | Pass |
| No purple SaaS default | Pass | Pass | Pass |
| Skip link planned | Pass | Pass | Pass |
| Static HTML prototype | Pass | Pass | Pass |
| Watch-class considered | Pass | Pass | Pass |

## Rubric (subjective axes marked *)

| Axis | Alpha | Beta | Gamma | Notes |
|------|-------|------|-------|-------|
| Originality* | 16/20 | 15/20 | 17/20 | Gamma most distinct from SaaS; Beta risks lifestyle |
| Brand fidelity | 14/15 | 14/15 | 13/15 | Alpha/Beta strongest logo monument |
| Typography* | 8/10 | 8/10 | 8/10 | All avoid Inter; Plex/Fraunces/Archivo justified |
| Composition* | 9/10 | 7/10 | 8/10 | Alpha asymmetry strongest; Beta CTA-pill caution |
| Accessibility | 12/15 | 11/15 | 12/15 | Automated axe not run yet; deduction for unverified |
| Clarity | 9/10 | 8/10 | 9/10 | Gamma density tradeoff noted |
| Responsive | 4/5 | 4/5 | 4/5 | Speculative until Playwright |
| Performance | 4/5 | 3/5 | 4/5 | Beta orb blurs + Fraunces heavier |
| SEO/migration | 4/5 | 4/5 | 4/5 | Prototypes only; SSG pending |
| Engineering | 4/5 | 4/5 | 4/5 | Brief quality high |

**Totals (approx):** Alpha **84**, Beta **78**, Gamma **83**. Target 95 requires a11y/perf evidence and full content shell.

## Decision (provisional)

**Accept Alpha as primary visual direction** for the SSG shell (Swiss rail + logo monument).  
**Borrow from Gamma:** monospace metrics strip on download page.  
**Borrow from Beta:** optional soft horizon only if a11y contrast and reduced-motion pass.

Hard reject until axe+Playwright: none of the three may ship as production chrome alone.

## Next

Implement Askama shell using Alpha BRIEF + generated tokens; migrate markdown; re-score with evidence.
