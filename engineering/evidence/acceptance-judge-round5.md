# Independent acceptance judge (A18) — round 5

No implementation in this document.

## Hard laws

Pass (axe 0 serious/critical after download shadow/radius neutralization; 61 routes; static HTML).

## Rubric

| Axis | Max | Score |
|------|-----|-------|
| Visual originality | 20 | 19 |
| Brand fidelity | 15 | 15 |
| Typography | 10 | 9 |
| Composition | 10 | 9 |
| Accessibility | 15 | 15 |
| Functional clarity | 10 | 9 |
| Responsive | 5 | 5 |
| Performance | 5 | 5 |
| SEO / content | 5 | 5 |
| Engineering | 5 | 5 |
| **Total** | **100** | **96** |

Perf raised after self-hosted IBM Plex (ADR-008); no Bunny CDN.

## Decision

**ACCEPT** engineering-branch Alpha as the verified preview replacement for local/CI builds.

**REJECT** production Zola removal until human authorizes deploy (law 19). Optional: browser `site_interact.wasm` when wasm32 toolchain exists.

Recorded strengths from Beta/Gamma remain in `design/candidates/` for future refine hypotheses.
