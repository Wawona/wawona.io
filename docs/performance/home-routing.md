# Home-origin navigation lifecycle

Base: c26622a1d4c13eac8a389693239af69bcf2470af. The previous hard boundary was originally associated with ScrollTrigger, which is no longer present. Every visit from home and back to home still replaced the whole document. The remaining homepage scripts use a carousel interval, global mouse and scroll listeners, IntersectionObserver callbacks, timers, animation frames and a GitHub release fetch. The existing head also contains homepage-specific critical fonts.

The new boundary remains deliberately narrow. A document initially loaded at home, with the deployment release stamp, can use the existing string route cache for home, docs and FAQ. The initial document retains its hero and donation critical faces. Other entry documents and unsupported route families still use canonical page loads when crossing the home boundary. Gallery remains a hard boundary; its own lifecycle needs separate work. No detached DOM pool or new dependency is added.

The homepage registers one abortable listener lifetime. The matching unmount cancels the carousel timer, reveal timeouts, scheduled animation frames, observer and pending release fetch. A removed hero-pill resize listener and empty mouse-track binding were dead work. Reveal styling is progressive enhancement: without script the content is readable.

The existing same-release docs fragment exporter now also generates the FAQ fragment. On the local Zola build this changes FAQ transport from 138 KiB HTML to 46 KiB JSON (raw); no additional request. Canonical HTML remains available and release disagreement still falls back to a real page load.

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

The benchmark uses Chromium, twofold CPU throttling, 40 ms added network latency, 2 MB/s download and 1 MB/s upload. Cold route activations use fresh browser contexts with the home document already loaded. Touch uses the actual hamburger and tap. Desktop hover and keyboard focus have 180 ms of intent lead time. Warm taps use the bounded route cache with no intent wait; browser Back activates home. These are controlled local measurements, not physical iPhone measurements or a guarantee of zero latency.

Initial exploratory measurements (five alternating first visits per mode), milliseconds from actual click/tap/Enter to target URL, routed content and two animation frames:

| Route | Touch before/after | Hover before/after | Keyboard before/after |
| --- | ---: | ---: | ---: |
| Docs | 303 / 222 | 310 / 145 | 260 / 163 |
| FAQ | 315 / 235 | 316 / 159 | 253 / 166 |

All sampled cold candidate activations stayed in the initiating document. Touch issued one target request; hover and keyboard had zero post-click requests after their explicit intent wait. The first experiment that parsed full FAQ HTML regressed cold latency and was rejected; these measurements are after adding the FAQ fragment.

The first local functional run verified eight profiles, 96 repeated browser Back/Forward round trips, light/dark, 390/1280px and reduced-motion variants. Each mounted home had one carousel interval, one reveal observer and one active abort signal. On leaving, all three returned to zero. A held release request was aborted, and its old DOM node did not change when the stale response was offered. Returning home retained hero/banner geometry, carousel selection, and prior scroll position. Gallery and direct docs-to-home continued to navigate canonically. No-script page content was visible and a native anchor still navigated.

The all-engine hosted regression matrix and final raw benchmark remain separate acceptance gates. Do not infer physical iOS Safari proof from the hosted WebKit engine.
