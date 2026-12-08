# Design laws (wawona.io)

Machine-readable twin: `laws.json`. Hard laws fail closed. Soft laws are artistic guidelines.

## Hard (machine-verifiable where noted)

1. **Brand from canonical assets.** Primary color source: `static/images/logo/Wawona-iOS-Default-1024x1024@1x.png` (`config.toml` `extra.logo`). Dark variant is secondary context only.
2. **Base32 is deterministic.** Same image bytes + same compiler version → identical `base32.{light,dark}.json`.
3. **Brand colors AOT.** No quantization or palette synthesis in the browser.
4. **Semantic tokens only.** Components consume tokens from `generated/tokens.css` / `tokens.rs`, not raw hex.
5. **Originality must not break usability.** Reject decorative changes that fail a11y or functional tests.
6. **Accessibility non-negotiable.** WCAG 2.2 AA hard gate. Critical axe failures reject the candidate.
7. **Decorative justification required.** Every non-semantic visual element needs a written rationale in the candidate brief.
8. **Typography hierarchy.** Heading levels and body measure must be intentional and consistent across routes.
9. **Spacing system.** Spacing uses the token scale only.
10. **Responsive layout.** 320–1920px viewports + TV and watch-class browsers: readable without horizontal pan for primary content.
11. **Content preservation.** Migration manifest parity before Zola removal from production build.
12. **Browser-native first.** Prefer HTML/CSS/native focus/selection over custom canvas or heavy JS frameworks.
13. **Runtime deps justified.** Every browser dependency listed in `engineering/decisions/` with size and purpose.
14. **Static discoverability.** All docs/posts/FAQ/download/gallery/donate content readable without WASM.
15. **Evidence for acceptance.** Every accepted change cites evidence artifacts under `engineering/evidence/`.
16. **Failed experiments documented.** Rejected candidates stay under `design/candidates/` with failure reasons.
17. **No self-approval.** Implementer ≠ acceptance judge for the same candidate.
18. **Hard constraints beat scores.** A 99/100 candidate that violates a hard law is rejected.
19. **No unauthorized public deploy.** Local preview and PR only until human authorization. **Authorized 2026-12-07:** `deploy_authorized = true`; GitHub Pages builds `cargo xtask` on `master`.
20. **Resource budgets.** Orchestration respects `engineering/graph/budgets.toml`.

## Amendments

- **2026-12-07, ADR-009 (owner directive).** Law 1: the palette source is the authored "Earth and Phosphor" set in `crates/website/src/styles/tokens.css`. The logo stays the brand mark and the Base32 compiler output is no longer the palette. Law 4: components still consume tokens, and the token file is hand-authored. Law 12: canvas is allowed for decoration and the hero demonstration, and no text, link, or control may exist only inside a canvas.

## Soft (subjective / artistic)

- Swiss / environmental / Yosemite / industrial inspiration without cloning another org identity.
- Avoid default AI SaaS chrome (purple gradients, bento spam, glow glass, pill overload) unless justified.
- Brand feels like the Wawona bridge icon: sky clarity, structural white, dual accent orbs (warm/cool), reflective calm.

## Acceptance rubric (100)

| Axis | Points |
|------|--------|
| Visual originality | 20 |
| Brand fidelity | 15 |
| Typography | 10 |
| Composition and spacing | 10 |
| Accessibility | 15 |
| Functional clarity | 10 |
| Responsive behavior | 5 |
| Performance | 5 |
| SEO and content preservation | 5 |
| Engineering quality | 5 |

Target ≥ 95/100 with zero hard-law violations.
