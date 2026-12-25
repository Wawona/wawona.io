# Home-origin navigation lifecycle

Base: c26622a1d4c13eac8a389693239af69bcf2470af. The previous hard boundary was originally associated with ScrollTrigger, which is no longer present. Every visit from home and back to home still replaced the whole document. The remaining homepage scripts use a carousel interval, global mouse and scroll listeners, IntersectionObserver callbacks, timers, animation frames and a GitHub release fetch. The existing head also contains homepage-specific critical fonts.

The new boundary remains deliberately narrow. A document initially loaded at home, with the deployment release stamp, can use the existing string route cache for home, docs and FAQ. The initial document retains its hero and donation critical faces. Other entry documents and unsupported route families still use canonical page loads when crossing the home boundary. Before the initial DOMContentLoaded cache seed, a click also keeps the canonical load. Gallery remains a hard boundary; its own lifecycle needs separate work. No detached DOM pool or new dependency is added. The measured direct-page compressed HTML overhead is +331 bytes for home, +469 for docs, +471 for FAQ, +478 for gallery and +462 for donation (gzip level 9, same build data). This is a small shared-script cost, not a reduction for direct cold pages.

The homepage registers one abortable listener lifetime. The matching unmount cancels the carousel timer, reveal timeouts, scheduled animation frames, observer and pending release fetch. A removed hero-pill resize listener and empty mouse-track binding were dead work. Reveal styling is progressive enhancement: without script the content is readable.

The existing same-release docs fragment exporter now also generates the FAQ fragment. On the local Zola build this changes FAQ transport from about 138 KiB HTML to 45 KiB JSON (raw), or 35,390 to 7,461 gzip bytes; no additional request. Canonical HTML remains available and release disagreement still falls back to a real page load.

Independent destination comparison found that FAQ direct load measured the Link/Copied button labels during DOMContentLoaded, while route restoration had skipped that initialization. The routed controls were incorrectly 62.84px wide versus 47.27px at 390px; at 1280px they were 66.31px versus 51.69px. Shared initialization now batches geometry reads before style writes for all 28 questions. Both routes match exactly at those two widths in settled Chromium captures, and the existing disclosure, keyboard and share behavior is preserved. Direct load keeps the original font-ready remeasurement. The test compares canonical geometry after any real CSS width transition has settled and checks both first routed and settled routed geometry within 1px (the earlier Firefox non-reduced-motion capture sampled the canonical transition mid-flight). Feedback timers are cleared when the FAQ leaves; a late clipboard response cannot change the newly displayed route.

## Reproduce

Build a clean base and this branch with the same Zola 0.22.1 binary, then run the existing deploy exporter. Use ports 8785 and 8786 respectively so all generated local URLs match.

```sh
(cd /path/to/base && zola build --base-url http://127.0.0.1:8785 --output-dir /tmp/home-before)
(cd /path/to/base && python scripts/export-doc-routes.py /tmp/home-before)
zola build --base-url http://127.0.0.1:8786 --output-dir /tmp/home-after
python scripts/export-doc-routes.py /tmp/home-after
python scripts/benchmark-home-routing.py --before /tmp/home-before --after /tmp/home-after --output /tmp/home-bench.json
zola build
python scripts/export-doc-routes.py public
python scripts/test-home-routing.py public --engine chromium
python scripts/test-home-routing.py public --engine firefox
python scripts/test-home-routing.py public --engine webkit
```

The benchmark uses Chromium, twofold CPU throttling, 40 ms added network latency, 2 MB/s download and 1 MB/s upload. Cold route activations use fresh browser contexts with the home document already loaded. Touch uses the actual hamburger and tap. Desktop hover and keyboard focus have 180 ms of intent lead time. Warm anchor activations use programmatic click and the bounded route cache with no intent wait; browser Back activates home. These are controlled local measurements, not physical iPhone measurements or a guarantee of zero latency.

Final controlled cold measurements (five alternating first visits per mode, except 15 for touch FAQ after the follow-up tail-latency check), milliseconds from actual click/tap/Enter to target URL, routed content and two animation frames:

| Route | Touch before/after | Hover before/after | Keyboard before/after |
| --- | ---: | ---: | ---: |
| Docs | 286 / 192 | 305 / 159 | 256 / 134 |
| FAQ | 350 / 272 | 327 / 174 | 291 / 144 |

All sampled cold candidate activations stayed in the initiating document. Touch issued one target request; hover and keyboard had zero post-click requests after their explicit intent wait. The first experiment that parsed full FAQ HTML regressed cold latency and was rejected; these measurements are after adding the FAQ fragment. The final release and pre-cache-seed guards were enabled in the measured candidate. The first five touch FAQ samples yielded 337/320 ms medians with a candidate 524 ms tail outlier (baseline max 400 ms); ten additional alternating pairs yielded 357/262 ms and maxima 643/396 ms. Across the 15 pairs, maxima were 643/524 ms. Not every sample is faster.

Warm measurements (nine activations per route/direction, after discarding the first activation of each route):

| Viewport and route | Home→page before/after | Back to home before/after |
| --- | ---: | ---: |
| 390px Docs | 228 / 70 | 226 / 79 |
| 390px FAQ | 258 / 90 | 210 / 78 |
| 1280px Docs | 254 / 85 | 209 / 75 |
| 1280px FAQ | 285 / 93 | 197 / 89 |

Median request events are 22→0 outbound and 27→1 returning. One 1280px FAQ return was 436 ms compared with a baseline maximum of 249 ms; these wall-clock samples include browser automation and host scheduling variance. A returning homepage requests its release list again; successful and rejected releases are not persisted by this change. Gallery remains a hard reload.

An additional in-page timing probe removes Playwright command overhead. With nine warm samples per route, click capture to MutationObserver route commit and first animation-frame opportunity respectively were 14.4/16.5 ms (390px docs), 26.1/30.5 ms (390px FAQ), 16.7/18.1 ms (1280px docs), and 34.0/37.3 ms (1280px FAQ). These are observed browser scheduling opportunities, not display scanout. The docs commit approaches one 60 Hz frame; first frame opportunity is slightly above it. FAQ is about two frames and still needs further CPU work.

### Retained memory

Chromium CDP counters after explicit garbage collection, 20 home return trips in each viewport, alternating docs and FAQ:

| Viewport | Documents | DOM nodes | JS event listeners | Used JS heap |
| --- | ---: | ---: | ---: | ---: |
| 390px baseline | 4 | 561 | 70 | 1.525 MB |
| 390px candidate | 4 | 567 | 81 | 2.344 MB |
| 1280px baseline | 4 | 562 | 70 | 1.527 MB |
| 1280px candidate | 4 | 568 | 81 | 2.349 MB |

The bounded HTML cache and same-document runtime cost an additional ~0.82 MB of used JS heap. In both viewports, the final ten candidate samples vary by no more than 1.500 KB, node/listener counts remain constant, and no additional retained documents appear. This observed plateau is not a guarantee for every route or unlimited session. The raw [receipt](home-routing-receipt.json) records each cold activation and each measured warm direction plus post-GC counts, and SHA-256 hashes of the measured runtime source. The harness uses the browser Back API for both baseline and candidate; the final run completed all 220 observations, plus 20 follow-up touch FAQ observations. An earlier retry stopped on an initial baseline home page load timeout, before timing a route activation. The measured route boundaries were unchanged; initial load setup timeout increased to 60 seconds.

The final local functional run verified eight profiles, 96 repeated browser Back/Forward round trips, light/dark, 390/1280px and reduced-motion variants. Each mounted home had one carousel interval, one reveal observer and one active abort signal. On leaving, all three returned to zero. A held release request was aborted, and its old DOM node did not change when the stale response was offered. Returning home retained hero/banner geometry, carousel selection, and prior scroll position. Gallery and direct docs-to-home continued to navigate canonically. No-script page content was visible and a native anchor still navigated.

The final branch integrates master 0c09f1658cc91aa58f8ec6958ef2a68dafa32b09, including the independently verified static 404 layout marker and early critical head. The shared base/header triggers on its unchanged 404 workflow rerun all three engines and four parser reloads per profile. The integrated base's markup before the SPA script is byte-identical to that master; the entire SPA script and later template are byte-identical to the previously measured and verified #46 candidate. The measurement hashes describe that prior route runtime; the receipt also records the final merged base and both unchanged segment hashes. The final all-engine hosted regression matrix remains a separate acceptance gate. Do not infer physical iOS Safari proof from the hosted WebKit engine.
