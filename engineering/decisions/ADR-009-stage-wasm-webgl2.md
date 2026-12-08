# ADR-009: The stage. A Rust WASM compositor layer over the static site

**Status:** Accepted by owner directive (deployed via cargo xtask → Pages)
**Date:** 2026-12-07
**Supersedes:** the visual direction of the accepted "Alpha" candidate. Extends ADR-007. Replaces ADR-008.

## Context

The owner asked for a redesign under the name "Organic Silicon and Yosemite Tactility". The brief rejects the generic SaaS look and asks for a site that behaves like a compositor: ordered dithering, film grain, glass surfaces, a draggable mini-compositor in the hero, sections that map in like damaged buffers, and live frame telemetry. It asks for a bespoke Rust and WebAssembly application with JavaScript limited to `wasm-bindgen` glue, and it asks that every word stays semantic, selectable, and readable by a screen reader.

The brief also asked for a choice between Leptos, Dioxus, and a custom `web-sys` canvas hybrid.

## Decision

Use a **custom `web-sys` and WebGL2 hybrid**. Do not adopt Leptos or Dioxus.

1. The Rust static site generator from ADR-007 keeps writing every page as finished HTML. All text, links, headings, and forms exist before any script runs.
2. One new crate, `crates/stage` (package `wawona-stage`), compiles to `wasm32-unknown-unknown`. It attaches to that HTML and owns everything that moves: the three WebGL2 surfaces, the window physics, the protocol log, the frame clock, the scroll reveals, the shader mode switch, and the theme switch.
3. `cargo xtask build` compiles the crate and runs `wasm-bindgen` in process through `wasm-bindgen-cli-support`, pinned to the same version as the `wasm-bindgen` crate. No external CLI is required.

## Why not Leptos or Dioxus

| Option | Reason |
|--------|--------|
| Leptos | Hydration ships a second copy of each page's structure inside the module, about 61 pages of Markdown that never change in the browser. A hydration mismatch breaks the page instead of leaving it static. |
| Dioxus | The same cost, plus a virtual DOM that the site has no use for. |
| Custom `web-sys` hybrid | The module is 140 KiB for the whole site, it holds no copy of the content, and a failure leaves working HTML behind. |

The interactive surface is small and specific (canvases, three windows, a handful of buttons). A reactive framework would be paying for a general solution to a problem the site does not have.

## Runtime architecture

- **Event handlers hold no state.** A listener pushes an `Input` value into a thread-local queue (capped at 256) and returns.
- **One writer.** All state changes happen inside the `requestAnimationFrame` callback. Each frame reads layout once, steps the physics, then writes styles and draws.
- **Fixed-step physics.** Springs integrate in substeps of 1/240 s, so a 60 Hz and a 120 Hz display reach the same result.
- **Throttled drawing.** The backdrop drifts slowly, so it redraws at 30 Hz in the full mode and 10 Hz in the soft mode instead of at the display rate. The glass canvas redraws on that cadence or when a window moved. With shaders off or reduced motion on, nothing animates.
- **Damage bookkeeping.** Windows and sections report the rectangles they changed. The damage shader mode draws those rectangles and lets them fade, so the debug view shows real state.
- **One shader, three layers.** The backdrop, the glass, and the cube demo share one GLSL ES 3.00 fragment shader selected by `u_layer`, so there is one program to compile and one place for the Bayer matrices.

## Failure behavior

| Failure | Result |
|---------|--------|
| The module fails to download or instantiate | The inline loader catches the error. The page stays static HTML. |
| WebGL2 is unavailable | Windows still drag and focus with CSS surfaces. The backdrop falls back to the CSS background. |
| The WebGL context is lost | The handler calls `preventDefault`, and the program and buffers are rebuilt on `webglcontextrestored`. |
| A Rust panic | The panic hook stops every listener and the frame loop, removes `wasm-on`, `reveal-on`, and `stage-gl` from the root, and resets the frame readout to `static // HTML`. Hidden sections become visible again. |
| `prefers-reduced-motion` | Springs are replaced by direct placement, reveals are instant, and the backdrop stops animating. |

Sections are only hidden for the reveal after the module sets `reveal-on`, so a visitor without WASM never sees an empty page.

## Law amendments (DESIGN_LAWS.md)

The owner's brief conflicts with three hard laws as written. They are amended, not removed.

- **Law 1 (brand from canonical assets).** The palette is now the authored "Earth and Phosphor" set in `crates/website/src/styles/tokens.css`: warm obsidian `#0E0F0E` and `#121110`, sunlit granite `#F4F1EA`, terracotta `#D96B43`, lichen sage `#7A9A7E`, and buffer cyan `#4ECDC4`. The logo stays the brand mark. The Base32 compiler stays in the tree and its output is no longer the palette source.
- **Law 4 (semantic tokens only).** Unchanged in intent. The token file is hand-authored instead of generated. Components still consume tokens. Shader colors are passed as uniforms read from those tokens.
- **Law 12 (browser-native first).** Canvas is allowed for decoration and for the hero demonstration. No text, link, or control may exist only inside a canvas. Focus, selection, and keyboard operation stay native.

Laws 6, 10, 14, and 19 are unchanged and still hard.

## Runtime dependencies (law 13)

| Asset | Size | Purpose |
|-------|------|---------|
| `wasm/wawona_stage_bg.wasm` | 140 KiB | The stage module. |
| `wasm/wawona_stage.js` | 34 KiB | Generated `wasm-bindgen` glue. |
| `fonts/fraunces-latin-var.woff2` | 118 KiB | Display serif (variable, SOFT and WONK axes). |
| `fonts/plus-jakarta-sans-latin-var.woff2` | 27 KiB | Body sans (variable). |
| `fonts/ibm-plex-mono-latin*.woff2` | 29 KiB | Mono, two weights. |

IBM Plex Sans from ADR-008 is removed. All fonts are self-hosted with `font-display: swap`.

Rust crates in the module: `wasm-bindgen`, `js-sys`, and `web-sys` with an explicit feature list. Nothing else. They are declared only for `wasm32`, so the pure modules build and test natively.

## Known debt

1. **JavaScript islands that predate the stage.** Search, the gallery lightbox, the FAQ share buttons, the donation banner dismiss, the download survey, the donate slider, and Mermaid are still small inline scripts. They work and they are tested. Moving them into the stage crate is the next step toward the zero-JavaScript goal, one island at a time.
2. **Theme flash.** The stored theme is read after the module boots, so a visitor who chose the light theme sees the dark theme for a moment on load. Fixing this without inline JavaScript needs the theme in a cookie read at build or edge time, which the static host cannot do.
3. **WebGPU.** The renderer is WebGL2 only. A `wgpu` backend would add about 1 MiB to the module for no visible change at this scene size.
4. **Law 17.** This change was implemented and reviewed by the same agent. It needs an independent acceptance pass against the rubric before any cutover.

## Verification

- `cargo test -p wawona-stage`: spring, window, stacking, protocol, damage, and settings tests run natively.
- `cargo xtask test`: site graph, manifest parity, fonts, feeds, and interaction checks.
- Manual pass in a browser at `http://127.0.0.1:8765/`: boot, frame readout, drag, focus, minimize, maximize, restore, keyboard move, shader modes, both themes, scroll reveals.

## Cutover

None. Law 19 authorized 2026-12-07. Production Pages builds `cargo xtask`.
