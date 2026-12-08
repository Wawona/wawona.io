# LQIP / resize_image parity (round 1)

Date: 2026-12-07

## What shipped

Build-time image processor in `crates/website/src/images.rs` (Zola `macros/image.html` parity):

- Decode PNG/JPEG from `static/`
- Emit `/processed/.../{stem}-w20.jpg` LQIP (quality 20)
- Emit width variants 400 / 800 / 1200 JPEG (quality 78)
- Markup: `.next-image-wrapper` + `background-image` LQIP + `<picture>` srcset

Wired into:

- `screenshot` shortcode figures (lightbox still hrefs full original)
- Gallery index cards
- Home hero slide strip (linux, machines-macos, machines-ipados, android-emu)

## Evidence

- `cargo xtask build` → 61 pages
- `dist/processed/images/wawona-screenshots/` → 56 files (14 sources × 4 sizes)
- `dist/index.html` and `dist/gallery/index.html` contain `next-image-wrapper` and `-w20.jpg` LQIP URLs

## Gaps vs Zola

- WebP sources not generated (JPEG-only; avoids extra codec dep). Acceptable for L11; WebP can follow.
- Homepage Zola carousel IDs (plasma/xfce/cosmic/weston) mapped to available gallery ids.
- Debug build resize was slow (~3 min with Lanczos); switched to Triangle.

## Next

- Re-run Playwright + axe on gallery/home
- Mark L11 image parity accepted when a11y stays green
