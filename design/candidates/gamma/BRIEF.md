# A06 Gamma: Technical industrial / graphics-engineering precision

## Hypothesis

Wawona's audience includes graphics engineers, compositor contributors, and packagers who judge sites by **signal density**: clear versioning, platform matrix hints, and honest specs. A technical-industrial layout (monospace grids, spec tables, HUD-style readouts, dark-friendly surfaces) signals "this project ships binaries" while still honoring brand tokens derived from the logo compiler: sky primary `#3c7bbe`, thermal warm `#bd7d57`, structure `#e0e8ed`. The homepage first screen should read like a **system status panel** with brand icon as telemetry glyph, not a marketing funnel.

## Composition and navigation approach

- **Grid:** Visible 8px baseline grid (CSS `linear-gradient` on `--base02` at low alpha); content in **max-width 72rem** container with **split hero**: left spec column, right brand viewport.
- **Nav:** Compact top bar, monospace section tags; underline active state in `--focus`.
- **Hierarchy:** H1 as system name; secondary line shows build channel / calver placeholder; tertiary links as inline code-styled anchors.
- **Density:** Accept higher information density in hero than Alpha/Beta, but **no** feature bento: one metrics strip only (platforms count, license, repo link).

## Typography

| Role | Font | Rationale |
|------|------|-----------|
| Display / H1 | **Archivo** (700, condensed) | Industrial grotesque; reads like instrumentation labels |
| Body | **Archivo** (400) | Unified family; technical but legible |
| Data / nav / code | **JetBrains Mono** | Version strings, hashes, keyboard paths |
| Fallback | `"JetBrains Mono", ui-monospace, monospace` | |

No Inter/Roboto/Arial for display. Tabular nums on all metrics.

## Base32 semantic token map

`generated/tokens.css` light/dark; semantic roles per compiler output.

| Semantic | Token | Light hex | Use in Gamma |
|----------|-------|-----------|--------------|
| Canvas | `--bg`, `--base00` | `#f5f9fe` | Page; grid overlay |
| Panel | `--bg-elevated` | `#d2d7dd` | Spec cards, nav |
| Inset | `--bg-recessed` | `#b0b6bd` | Metric wells |
| Primary ink | `--fg` | `#1c252f` | Headlines |
| Secondary ink | `--fg-muted` | `#525b64` | Labels |
| Brand / link / focus | `--base0D`, `--link`, `--focus` | `#3c7bbe` | CTA, focus, active nav |
| Thermal / warn | `--base08`, `--warning` | `#bd7d57` | Warm orb LED, alert stripe |
| Cool channel | `--base0C` | `#3c7bbe` | Cool orb LED, info |
| Structure / cable | `--base0F` | `#e0e8ed` | Logo plate, cable graphic |
| Deck | `--base10` | `#876b5b` | Accent bar under logo HUD |
| High readouts | `--base1C`-`--base1F` | `#6397ee` to `#6f94ef` | Optional sparkline accents (decorative) |
| Code surfaces | `--code-bg` | `#d2d7dd` | Inline code, terminal blocks |
| Borders | `--border` | `#8f969f` | 1px spec dividers |
| CTA | `--button-bg` / `--button-fg` | `#3c7bbe` / `#f5f9fe` | Download |
| Error | `--error` | `#bd7d57` | Build failure callouts |

Dark default-friendly: `--bg` `#010610`, `--fg` `#d9dfe5`, panels `#141e2a` / `#303a45`; LEDs keep saturated `#3c7bbe` / `#bd7d57`.

## Homepage first-viewport structure

1. Skip link.
2. **Top nav:** monospace breadcrumb `wawona.io / status` + links.
3. **Split hero:**
   - **Left:** Archivo H1; mono tagline; bullet spec list (Host Wayland, Smithay, multi-target); **Download** CTA as primary button; secondary text link to docs.
   - **Right:** Logo inside HUD frame (border `--border`, inner glow `--base0F`); two LED dots (warm/cool); faux readout lines in mono (`sky #3c7bbe`, `warm #bd7d57`).
4. **Metrics strip** (single row): e.g. `macOS · iOS · Android · Linux` in mono on `--bg-recessed`.
5. No icon bento, no purple gradients, no testimonial carousel.

## Docs reading layout

- **Docs as spec sheet:** Fixed top bar; left index as **numbered mono list**; content column with JetBrains Mono for all code fences; tables with 1px borders `--border`.
- H2 prefixed with `##` visible styling in margin (gamma motif).
- Syntax colors reference base08 (strings/warn), base0D (keywords), base05 (comments).

## Mobile / watch-class adaptations

- **Mobile:** Stack hero (HUD above copy); metrics strip scrolls horizontally; nav condenses to mono menu.
- **Watch-class:** Show only wordmark, one-line mission, Download CTA; hide metrics and HUD chrome.

## Tradeoffs

- High density can intimidate non-technical visitors; needs plain-language subhead.
- Visible grid may clash with strict minimalism preferences.
- Archivo Condensed less distinctive at small sizes; must enforce size floor.

## What makes it unmistakably Wawona

Logo HUD displays **compiler-verified anchors** from `Wawona-iOS-Default`: sky `#3c7bbe`, warm orb `#bd7d57`, structure `#e0e8ed`, deck `#876b5b`; copy names Wayland compositor and download as ship path, not abstract "workspace."

## Explicit anti-patterns avoided

- No generic devtool purple/black theme ignoring brand tokens
- No bento marketing grids
- No Inter/Roboto/Arial display
- No fake terminal animation spam
- No raw hex in markup (CSS variables only)
- No carousel logos or "trusted by" rows in viewport 1