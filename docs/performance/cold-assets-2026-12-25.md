# Cold asset audit, 25 December 2026

Base: `cf5addc7634e6b9cd2091229883570f80e933732`. Zola 0.22.1. Each first visit uses a new browser context, reduced motion, 390 × 844 CSS pixels, DPR 3, Chromium 151.0.7922.34 with 2× CPU throttling, 40 ms network latency and 2 MB/s download. A/B order alternates. The old Google Fonts response and exact WOFF2 bytes are replayed locally with 120 ms delay per remote request. Other external requests are blocked in both builds. These are controlled measurements, not field performance or a live network speed claim.

| Route | Ready median, ms | FCP median, ms | LCP median, ms | Local resource bytes (excluding document and replayed remote font bytes) |
| --- | ---: | ---: | ---: | ---: |
| Home | 1379 → 802 | 388 → 300 | 1460 → 992 | 1,862,397 → 1,284,139 |
| Docs | 765 → 742 | 392 → 408 | 560 → 528 | 302,755 → 346,227 |
| Gallery | 1316 → 776 | 500 → 348 | 692 → 496 | 1,913,134 → 1,006,009 |

Five runs per variant. Home and gallery median image resource transfer fell from 1,238,636 to 692,238 bytes and 1,610,379 to 659,782 bytes respectively. Every page lost all three external font requests (one stylesheet and two font subsets in these runs). The docs local byte rise reflects moving the remote fonts to the first-party origin; its FCP did not improve in this sample. Individual samples are noisy: the benchmark is not proof of a latency improvement on every device and route.

A WebKit 26.5 smoke pair showed ready 1431 → 962 ms home, 768 → 576 ms docs, 818 → 727 ms gallery. It is one pair, not a statistical result. Chromium responsive and dark/light interaction checks passed on 390px at DPR 1 and 3, and 1440px at DPR 1. The project CI checks all three engines. Local Firefox failed to start due to a headless framebuffer error, so Firefox acceptance depends on hosted CI.

## Fixes

- Preserve the exact Google Fonts variable subset files and Unicode ranges locally, including both weights/styles and both families. No external font stylesheet or font origin remains on the render path. The source manifest preserves every original URL, SHA-256, byte length, and the original CSS hash. Both fonts are SIL Open Font licensed.
- Convert the existing two JetBrains Mono TTF faces to lossless WOFF2 (228,560 → 78,900 bytes). Glyph order, codepoint maps, horizontal metrics, and all reconstructed glyph coordinates match. Keep the old files as published assets.
- Fix Tera loop scope so responsive WebP URLs survive build output rather than silently falling back to the largest JPEG. The carousel sizes reflect the actual desktop frame. The original full-size gallery image remains available for the lightbox.
- Skip the slider font preload outside its two form routes, and remove the unused social image preload (the GitHub mark is inline SVG).

The added local font variants cost about 0.97 MB of static storage, not per-visit transfer. No new runtime dependency.

## Reproduce

Build the old and new worktrees with `zola build --base-url http://127.0.0.1:8775 --output-dir /tmp/cold-before` and `zola build --base-url http://127.0.0.1:8776 --output-dir /tmp/cold-after` respectively. Run the existing search index compactor on both. Then:

```sh
python scripts/benchmark-cold-assets.py --before /tmp/cold-before --after /tmp/cold-after --screenshots /tmp/cold-shots --output /tmp/cold-report.json
zola build
python scripts/test-cold-assets.py --engine chromium
python scripts/test-cold-assets.py --engine firefox
python scripts/test-cold-assets.py --engine webkit
```

The benchmark collects reports and screenshots, not a universal speed guarantee. The browser gate checks actual production image selection and font loading plus carousel interactions. Hosted verification includes the existing site consistency checks.
