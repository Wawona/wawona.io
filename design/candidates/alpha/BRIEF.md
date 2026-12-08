# A04 Alpha: Swiss / architectural editorial

## Hypothesis

Visitors trust Wawona when the site reads like engineered infrastructure, not a startup landing page. An asymmetric Swiss editorial shell (strong left axis, generous negative space, typographic hierarchy over illustration) lets the canonical logo act as a **monument**: sky field (`--base0D`), twin accent orbs (`--base08` warm, `--base0C` cool), and bridge structure (`--base0F`) sit in a deliberate compositional frame while copy stays sparse and factual. Navigation stays visible but quiet so docs and download remain one deliberate gesture away.

## Composition and navigation approach

- **Grid:** 12-column mental model with a fixed **240px left rail** on desktop; content block starts at column 4, hero headline bleeds into columns 4-11 while logo/brand mark occupies column 1-3, vertically centered in the first viewport.
- **Asymmetry:** Primary H1 left-aligned with a **hanging rail label** (small caps section tag) above; no centered hero stack.
- **Nav:** Persistent left rail: wordmark, primary links (Docs, Download, GitHub), secondary (Blog, Contributor). Top bar on mobile collapses to a single row with menu disclosure.
- **Rhythm:** Horizontal rules at `--border` (`#8f969f` light) segment sections; one CTA band per viewport maximum below the fold.

## Typography

| Role | Font | Rationale |
|------|------|-----------|
| Display / H1-H2 | **IBM Plex Sans** (600/700) | Neo-grotesque with engineering pedigree; not Inter/Roboto; pairs with Swiss grids |
| Body | **IBM Plex Sans** (400) | Same family for calm continuity |
| Labels / metadata | **IBM Plex Mono** (500, small caps tracking) | Catalog numbers, version strings, doc section IDs |
| Fallback | `system-ui, sans-serif` | When CDN blocked |

Load via `fonts.googleapis.com` (Plex only). Line-height: 1.15 display, 1.55 body. Max measure: 38rem for prose.

## Base32 semantic token map

Sourced from `generated/tokens.css` and `generated/base32.light.json` (canonical logo compile).

| Semantic | Token | Light hex | Use in Alpha |
|----------|-------|-----------|--------------|
| Page ground | `--bg` / `--base00` | `#f5f9fe` | Main canvas; cool sky wash |
| Elevated chrome | `--bg-elevated` / `--base01` | `#d2d7dd` | Left rail background |
| Recessed | `--bg-recessed` / `--base02` | `#b0b6bd` | Hover plates, selection |
| Primary text | `--fg` / `--base07` | `#1c252f` | Headlines, body |
| Muted | `--fg-muted` / `--base05` | `#525b64` | Captions, rail secondary links |
| Sky / brand | `--brand-primary`, `--base0D` | `#3c7bbe` | Links, focus ring, CTA fill |
| Warm orb (logo) | `--base08`, `--warning` | `#bd7d57` | Accent rule, warm dot marker |
| Cool orb | `--base0C`, `--link` | `#3c7bbe` | Cool dot marker, inline emphasis |
| Bridge / structure | `--base0F` | `#e0e8ed` | Logo backdrop panel, deck stripe fill |
| Deck plank echo | `--base10` | `#876b5b` | Thin horizontal accent under hero |
| Borders | `--border` / `--base03` | `#8f969f` | Rules, rail divider |
| CTA | `--button-bg` / `--button-fg` | `#3c7bbe` on `#f5f9fe` | Primary download button |
| Code in docs | `--code-bg` | `#d2d7dd` | Inline code blocks |

Dark appearance: `--bg` `#010610`, `--fg` `#d9dfe5`, brand accents unchanged at `#3c7bbe` / `#bd7d57`.

## Homepage first-viewport structure

1. **Skip link** to `#main` (focus `--focus` `#3c7bbe`).
2. **Left rail:** Wawona wordmark + compact nav (no hamburger on wide screens).
3. **Hero band (asymmetric):** Large logo tile on sky panel (`--base0F` card on `--base00`), beside:
   - Eyebrow: "Wayland compositor"
   - H1: "Run desktop software on your hardware."
   - One line subcopy (fg-muted).
   - Single primary CTA: **Download** (`--button-bg`).
4. **No** feature bento, **no** gradient purple, **no** three-column icon row in viewport 1.
5. Optional: thin warm/cool orb dots flanking the headline (8px circles, base08/base0C).

## Docs reading layout

- **Three-pane on xl:** Rail (nav tree) | Article (65ch) | On-this-page (mono anchors).
- Article: H2 with top border `--base01`; code blocks on `--code-bg`; links `--link`.
- Version badge in mono using `--base05`.

## Mobile / watch-class adaptations

- **Mobile:** Rail becomes top bar + slide-over drawer; hero stacks logo above type; CTA full-width.
- **Tablet:** Rail narrows to icons + labels.
- **Watch-class (narrow):** Single column; hide on-page nav; CTA sticky bottom bar; typography scales down one step; touch targets 44px min.

## Tradeoffs

- Left rail consumes horizontal space; marketing teams may want centered heroes.
- Plex adds a font request; system-ui fallback is less distinctive.
- Asymmetry can feel "empty" without strong photography; we lean on logo monument instead.

## What makes it unmistakably Wawona

Logo-forward tile with **sky `#3c7bbe`**, **warm orb `#bd7d57`**, **cool orb `#3c7bbe`**, **structure white `#e0e8ed`**, and deck echo `#876b5b` in composition; copy stresses Wayland/host compositor mission, not generic "productivity OS."

## Explicit anti-patterns avoided

- No purple/indigo SaaS gradients
- No six-tile bento in hero
- No Inter, Roboto, or Arial as display
- No centered-only template hero
- No raw hex in components (tokens only)
- No carousels or autoplay video in viewport 1