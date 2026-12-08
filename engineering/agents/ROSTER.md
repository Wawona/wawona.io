# Agent roster (A00–A18)

Shared mission: `engineering/laws/DESIGN_LAWS.md` + this repo's `AGENTS`-level product facts.
Graph: `engineering/graph/state.json`. Budgets: `engineering/graph/budgets.toml`.

| ID | Role | Status |
|----|------|--------|
| A00 | Master orchestrator | Active |
| A01 | Computational color scientist | Base32 v1.0.0 shipping |
| A02 | Brand architect | visual-identity.json |
| A03 | Art director | Candidate briefs reviewed next |
| A04 | Design Alpha (Swiss) | BRIEF + prototype |
| A05 | Design Beta (Yosemite) | BRIEF + prototype |
| A06 | Design Gamma (Industrial) | BRIEF + prototype |
| A07 | WASM architect | ADR-007 accepted |
| A08 | Content migration | Inventory + 61-node scan |
| A09 | UX architect | Pending accept phase |
| A10 | Frontend implementation | Stub SSG live |
| A11 | Originality critic | Pending comparison |
| A12 | Accessibility | Hard gate pending Playwright/axe |
| A13 | Performance | Baseline pending |
| A14 | SEO | Sitemap stub; feeds pending |
| A15 | Adversarial QA | Pending |
| A16 | Graph engineer | graph-engine crate |
| A17 | Integration | Owns merges to accepted |
| A18 | Acceptance judge | Not self-approve; deploy=false |

Concurrency: max 4. Competing designs use isolated dirs under `design/candidates/`.
