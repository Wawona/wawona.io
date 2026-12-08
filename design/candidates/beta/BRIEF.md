# A05 Beta: Yosemite environmental modernism

## Hypothesis

Wawona's bridge-in-sky icon already encodes **place**: granite, mist, water, suspension cables. A Yosemite-adjacent environmental modernist skin (organic curves, restrained photography or abstract horizon bands, warm stone against cool air) makes the site feel **rooted in California landscape discipline** without kitsch. Semantic tokens from the logo supply the atmosphere: airy `--base00` sky wash, `--base0D` horizon blue, `--base08` sunset orb, `--base0F` mist/structure. Users should feel calm enough to read docs and bold enough to download.

## Composition and navigation approach

- **Horizontal bands:** Full-bleed sky gradient (token-driven, not arbitrary purple) with soft curved **horizon clip** separating hero from content; navigation floats on a translucent elevated bar (`--nav-bg` at ~92% opacity).
- **Organic restraint:** Rounded containers (concentric radii per site law), no sharp bento boxes; at most **two** soft cards below fold.
- **Nav:** Top center wordmark; links right (Docs, Download, Learn); mobile: bottom tab bar for primary actions.
- **Flow:** Scroll reveals a single "bridge" metaphor line (SVG cable curve in `--base0F` / `--base03`) guiding eye to CTA.

## Typography

| Role | Font | Rationale |
|------|------|-----------|
| Display | **Fraunces** (soft serif, optical) | Organic warmth; evokes park signage and editorial nature writing |
| Body | **Source Sans 3** | Humanist sans, highly readable for long docs; open license |
| Accent / quotes | **Fraunces Italic** | Pull quotes in docs |
| UI labels | **Source Sans 3** (600) | Nav and buttons |
| Fallback | `Georgia, "Source Sans 3", sans-serif` | |

Avoid Inter/Roboto/Arial for headlines. Sizes: display clamp(2.5rem, 5vw, 4rem); body 1.0625rem.

## Base32 semantic token map

From `generated/tokens.css` / `brand-analysis.json` (`primary_sky` `#3c7bbe`, `accent_warm` `#bd7d57`, `structure` `#e0e8ed`).

| Semantic | Token | Light hex | Use in Beta |
|----------|-------|-----------|-------------|
| Sky atmosphere | `--bg`, `--base00` | `#f5f9fe` | Hero atmosphere base |
| Mist layer | `--base0F` | `#e0e8ed` | Horizon fog, logo glow |
| Deeper sky | `--base0B`, `--base0D` | `#3c7bbe` | Gradient stop, links |
| Lighter sky lift | `--base1C` | `#6397ee` | Subtle gradient highlight (decorative only) |
| Warm sun/orb | `--base08`, `--base0A` | `#bd7d57`, `#d7956f` | Orb, sunset accent, warning callouts |
| Stone / earth | `--base10`, `--base12` | `#876b5b`, `#856c59` | Deck plank echoes, earthy dividers |
| Cool water | `--base11`, `--base0C` | `#5c7392`, `#3c7bbe` | Secondary accents |
| Text on sky | `--fg` | `#1c252f` | Headlines |
| Muted copy | `--fg-muted` | `#525b64` | Supporting text |
| Nav glass | `--nav-bg` | `#d2d7dd` | Frosted bar |
| Border | `--border` | `#8f969f` | Soft separators |
| CTA | `--button-bg` | `#3c7bbe` | Download; `--button-fg` `#f5f9fe` |
| Success path | `--success` | `#3c7bbe` | Positive install states |

Dark: `--bg` `#010610`, elevated `#141e2a`; warm/cool accents hold hue.

## Homepage first-viewport structure

1. Skip link.
2. **Frosted top nav** over sky band.
3. **Hero:** Center-weighted but not SaaS-cliche: large logo with soft reflection gradient (`base0F` to transparent); H1 Fraunces; subhead; **one** pill CTA Download.
4. Decorative: two blurred orbs (CSS, base08 left, base0C right) at low opacity behind logo, mirroring icon composition.
5. Below fold (not in first paint): one wide prose band "Host Wayland. Launch apps." No icon grid in viewport 1.

## Docs reading layout

- **Docs shell:** Top nav persistent; left tree in rounded panel (`--bg-elevated`); article on `--bg` with generous padding; max-width 42rem.
- Fraunces for doc titles; Source Sans for body; code in `--code-bg` with rounded corners.
- "Trail markers" for H2: small warm dot (`--base08`) in margin.

## Mobile / watch-class adaptations

- **Mobile:** Bottom nav (Docs | Download | Menu); hero orb blurs reduced for performance; CTA sticky above safe area.
- **Tablet:** Side tree for docs when width allows.
- **Watch-class:** Strip decorative orbs; single-column hero; download as sole primary action; collapse doc tree to search-first.

## Tradeoffs

- Fraunces + gradients risk feeling "lifestyle" if copy is weak; requires disciplined product language.
- Environmental metaphor may obscure technical credibility unless docs path is obvious.
- Decorative SVG curves need performance budget on low-end devices.

## What makes it unmistakably Wawona

Canonical color story from the **1024 logo**: sky field, glossy bridge structure, **warm left orb `#bd7d57`**, **cool right orb `#3c7bbe`**, reddish deck tones (`#876b5b`), soft reflection (`#e0e8ed`). Bridge-and-horizon layout ties to Swinging Bridge / host Wayland narrative without clipart.

## Explicit anti-patterns avoided

- No stock national-park photography as hero (abstract tokens only in v1)
- No purple SaaS gradient stacks
- No bento feature spam
- No display Inter/Roboto/Arial
- No more than one primary CTA in first viewport
- No raw hex outside token variables