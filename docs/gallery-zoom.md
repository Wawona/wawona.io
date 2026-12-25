# Gallery image scaling

The gallery grid uses resized thumbnails. Opening an image already fetches the original JPEG. The originals range from 240 × 240 to 3840 × 2160 pixels. Enlarging a 240-pixel source cannot recover detail that was never recorded.

The lightbox keeps the existing image transform while moving the zoom slider or dragging. At rest, a lazily loaded detail renderer draws the visible source crop with native high-quality Canvas interpolation at the display's device pixel ratio. For an enlargement beyond the source's native pixel density, the worker adds a conservative luminance-only sharpening pass. Flat color and small JPEG noise are left alone; each channel changes by at most 10 out of 255 levels. There are no generated image files or dependencies in the production renderer.

The canvas is limited to 4,000,000 physical pixels (16 MB of pixel storage). The worker is limited to 2,000,000 pixels (8 MB of transferred RGB-alpha data plus a 2 MB luma buffer). These are explicit allocation limits, not measurements of total browser or GPU memory. Very large views keep normal browser interpolation rather than lowering their resolution. The worker is only requested when needed. New interactions invalidate stale results, without killing an in-flight transferred-buffer operation. There is at most one operation in flight, and idle worker and canvas backing stores are released. Canvas or worker refusal is not an error for the viewer. The original remains visible. At 100% zoom no detail canvas is used.

A CSS dimension-only experiment did not materially improve text. A naive main-thread unsharp pass took 54-69 ms for roughly 1.1-1.5 million pixels and was rejected. The bounded worker avoids that main-thread pixel loop. The first-paint layout, grid and original image fetches do not change.

## Reproduce

The Gallery zoom rendering pull request workflow builds the actual base and candidate with Zola 0.22.1, then checks Chromium, Firefox and WebKit with Playwright. It records matched actual-gallery captures at 100%, 200%, 400% and 500%, at device pixel ratios 1 and 2 on desktop and 3 on mobile. The test includes actual photo sources, a low-resolution watch screenshot, zoom, drag, reset, navigation, keyboard and touch entry. It also verifies zero original-image refetches during zoom, no detail-module request on entering the gallery and no stale sharpened frame on reset. The workflow additionally builds both variants at one origin and requires exact equality of every non-gallery HTML page, with at most 1 KiB compressed growth in gallery HTML. Each browser enters and leaves the gallery through the real homepage links, then opens the lightbox after browser Back. Each browser repeats 50 actual 500% zoom, pan and reset cycles against both builds, including cancellation while refinement is in flight.

```sh
zola --root /path/to/base build --base-url http://127.0.0.1:18780 --output-dir /tmp/gallery-base
zola build --base-url http://127.0.0.1:18781 --output-dir /tmp/gallery-candidate
python3 scripts/test-gallery-zoom.py \
  --baseline-dir /tmp/gallery-base --candidate-dir /tmp/gallery-candidate \
  --engine chromium --screenshots /tmp/gallery-shots --report /tmp/gallery-zoom.json
```

Pillow is used by the test only. The report gives actual screenshot deltas, geometry, crop size, refinement mode and two-frame input timings. Screenshot delta is not a sharpness score; inspect edges visually. Device hardware, Safari on a real iPhone and total browser memory still need separate measurement.
