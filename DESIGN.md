# Wawona.io Design Philosophy

**One website. Quiet confidence, immediate response, verifiable information.**

Wawona.io is the public home of a native, rootless Wayland compositor. Its job is to help people understand Wawona, find the right information, install or contribute where supported, and inspect the real state of development. It is not a marketing funnel, a generic dashboard, or a replica of a native Wawona application. The web is its native environment.

This document is the canonical website design standard. It applies to all public pages, shared components, content, tools and future page types. The Wawona product follows [Wawona's North Star](https://github.com/Wawona/Wawona/pull/259); the website must present the product accurately and follow the standards of the web. Existing site rules on voice, screenshots, selection and radii remain in force.

## 1. A coherent visual language

Keep the recognizable Wawona identity in both light and dark appearance. Use the current Apollo theme and shared `static/css/custom.css` as the baseline; improve the system rather than introducing a different style on each page.

- One shared typography hierarchy: consistent page title, lede, section headings, body text, supporting metadata, inline code and link treatment. Use weight, size and spacing to communicate hierarchy. Avoid dense, tiny secondary text or oversized headings that crowd content.
- Use existing semantic theme colors: page and surface backgrounds, text levels, divider/border, accent and focus. Orange is the Wawona accent. Ordinary links are orange text and underline on hover, not a rectangular orange fill. Accent-filled primary buttons and selection may use white text. Color is not a substitute for a label or icon.
- Keep the existing rounded visual language: cards and banners 12-26px, controls generally 10-12px, pill shapes for chips and badges. Follow the existing concentric-corner rule for nested shells. Do not rewrite the whole site's radii or introduce gratuitous new tokens.
- Use a consistent spacing rhythm and alignment with the existing page gutters and title/lede treatment. Dense evidence lists should be compact without cramped text or touching borders. Avoid empty space created by fixed row heights, gratuitous nesting, or oversized hit backgrounds. Fit the content naturally.
- Reuse common controls: text links, actions, cards, disclosure rows, status badges, search, navigation, tables and focus indicators. Use the same hover, pressed, disabled and keyboard focus behavior for the same purpose. Scope styles to those components so generic selectors cannot override unrelated controls.
- Use real project artwork and screenshots through the gallery catalog. Avoid stock illustrations, decorative effects, excessive gradients, motion or new icon fonts that do not add meaning. Use the existing icon system and asset pipeline.

## 2. Readability first, at every density

People should understand a page at a glance, then read deeper without having to decode the interface.

- Every page has one clear purpose, a meaningful heading and a concise introduction. Place the primary task first. Use scannable sections, short paragraphs, obvious labels and whitespace.
- Prefer a direct link to canonical information over repetitive prose. Use tables for comparisons and structured rows for evidence. Support long paths, protocol names and technical text with wrapping or intentionally scrollable code/table regions; no clipped controls, inaccessible columns or accidental horizontal page scroll.
- Write like a person. Spell out acronyms on first use in each Markdown article, use concrete terms, avoid em dashes, generic artificial-intelligence phrasing and marketing claims. Explain how to use information, not just what a feature is called. Keep newcomers, users and developers in mind.
- Do not confuse public compatibility evidence with support/contact/donation. Compatibility lives at `/compatibility/`; it is discoverable through contextual links, not a primary navbar entry. Preserve navigational history and deep links, including legacy redirects where needed.

## 3. Evidence before claims

The compatibility atlas is a readable overview of actual Wawona capabilities and a work map for developers and agents. It must make the truth easier to see than the underlying logs.

- Reflect `ALL_TARGETS`, native capability limits, Exact UI and Wayland protocol evidence from the North Star, not guessed support. Distinguish planned, not run, unknown, blocked, partial, verified and evidenced unavailable. Use stable, accessible, consistently labeled status colors. Never equate a passing build with a working product, or a protocol catalog with a host capability.
- A treemap is a visual index, not a wall of raw data. Provide progressive disclosure, a text alternative, filtering/search where useful, compact rows, and a readable detail inspector. Show selected state, evidence, next action, verification steps and source links. Copy task must return real structured text with canonical paths, condition, pinned sources and context, not just the visible label.
- Keep raw logs and backend error details available in secondary disclosures. State refresh and proof staleness separately; last-known data is not current proof. Clearly identify branch, commit, observation time, device/profile and limitations. Preserve historical evidence rather than replacing it with optimistic status.
- Keep published data, branch inventory and source proofs synchronized; a stale or unreachable source is visible. Use machine-readable, versioned endpoints and stable deep links so agents and humans can use the same source of truth. No false green.

## 4. Native web interaction, adaptive layout and accessibility

Use semantic HTML, the browser's normal interaction model, and the platform design guidance in [HTML](https://html.spec.whatwg.org/), [Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/) and [ARIA authoring practices](https://www.w3.org/WAI/ARIA/apg/). Aim for WCAG 2.2 AA; never claim conformance without an audit.

- Browser history, back/forward, focus, anchors, links, text selection, keyboard shortcuts and scrolling must behave predictably. Use actual buttons, links, inputs and disclosure elements with accessible names and visible focus. No fake clickable divs or inaccessible hover-only actions.
- Adapt from phones and tablets to large desktops without changing meaning. Respect safe areas, text scaling, reduced motion, theme preference, contrast, pointer/touch and keyboard. On small screens, stack meaningful sections rather than squeezing a desktop grid. Use appropriate minimum targets and spacing, preserve readable text and allow longer labels to wrap.
- Keep a single natural page scroll where appropriate. Preserve iOS Safari/WebKit overscroll behavior and sticky layout. Nested docs panes and table/code regions must not steal the root scroll or create scroll traps. Test links after partial scrolling, navigation, hash jumps and back/forward.
- Use progressive enhancement: essential content and navigation work before optional JavaScript, and failures degrade clearly. Keep controls responsive during network delays. No unavailable functionality disguised as a working button.

## 5. Performance is a design feature

The site should feel immediate without trading away the interface or its integrity. Zola-generated static HTML and CSS are the default. Use simple browser-native technology first.

- Keep navigation fast and preserve the current instant-feeling transitions, including touch and keyboard. Only fetch or prewarm data when it helps the task; do not load full galleries, search indexes or compatibility datasets unnecessarily on unrelated pages. Cache and reuse appropriately.
- Optimize images, use existing fonts/assets with sensible delivery, minimize client JavaScript, requests and dependencies. Prefer deletion and shared components to new abstractions and wrappers. Bundle or defer only when real measurements support it.
- Benchmark comparable before/after builds with a fixed environment, route and interaction, same cache/network conditions, multiple samples and median/tail. Record first render, navigation duration, transfer bytes, request count, client work, output size and authored/dependency changes where applicable. Do not silently trade slower primary interactions for a smaller artifact. Reject unmeasured claims.

### 2028 moonshot targets

Treat these as intentionally extreme engineering ambitions, not release claims or reasons to cut features:

- Instant-feeling interaction for every route. Warm click-to-visible p95 at or below one 60Hz frame (16.7ms), and favorable-network cold navigation below 100ms; approach the actual network round-trip lower bound in constrained conditions. Aim for a 1ms synchronous interaction budget.
- Zero avoidable network round trips, duplicate requests or redundant bytes. Fully cached routes should require no network transfer. Target under 20 KiB compressed initial JavaScript and under 100 KiB critical transfer including assets, ultimately approaching zero JavaScript and 10 KiB critical transfer on static routes.
- Zero avoidable layout shifts, long tasks, unnecessary rendering, dead code, dependency bloat, security vulnerabilities, accessibility blockers, broken links and incorrect or stale evidence.
- 100/100 independent visual consistency, readability, accessibility and performance goals, with evidence from real browsers and device profiles. Preserve features, usefulness, all design rules and security.

Record the measured gap to each goal; research and test the most aggressive credible ways to eliminate it. Consider native browser speculation and prerendering, back-forward cache eligibility, immutable content-addressed assets, better static rendering, reduced DOM and JS, font and image delivery, and CDN/cache behavior. Respect browser support, bandwidth, memory, privacy and the freshness of live evidence. Compare strategies fairly rather than adding a technology for its own sake. Do not equate test scores with field performance or claim zero latency.

## 6. Design review and acceptance

The site earns its quality through objective tests and independent visual review, not the agent's opinion.

For each change:

1. Inspect the current live page, shared components, adjacent routes and existing design rules. Capture a baseline. Identify the actual problem and the smallest shared correction that resolves the class of defect.
2. Build with the repo's pinned Zola toolchain. Test direct entry and in-site navigation; preserve deep links, copy actions, data status and existing page behavior.
3. Exercise Chromium, Firefox/Gecko and WebKit in light and dark appearance at narrow mobile (320 and 390 CSS px), tablet (768px), desktop (1440px) and wide desktop (1780px) where relevant. Test expanded/collapsed, hover, focus, keyboard, touch, text scaling, long labels and content. Verify no unintended horizontal overflow, clipping, inconsistent gaps or nested scroll regression. A desktop WebKit test is not actual iOS Safari device proof.
4. Compare the changed route with home, posts, docs, FAQ, gallery, download and compatibility pages. Check shared chrome, typography, links, controls, cards, spacing, status and scrolling. Use real matched screenshot/recording evidence when visual behavior changes; include the actual tested commit, viewport/theme, browser and reproduction steps. State missing device or browser checks.
5. Verify factual content, accessibility and performance budgets. Review changed dependencies, duplication and authored lines. Preserve historical evidence, accurate URLs, security and private data. Run existing CI. Keep changes in a focused pull request; no false pass or self-grade.
6. Independently score 100 points: visual consistency (25), readability and information hierarchy (25), responsive/accessibility/interaction behavior (25), speed and maintainability (15), evidence accuracy (10). Target at least 90 with no critical defects and no verified regression. A build pass is not a design pass.

Daily audit and polish through December 31, 2028: identify and prioritize the largest real problems, consolidate existing components and eliminate redundant code/content with measured before/after results. Never redesign solely to produce activity. If no measurable improvement exists, retain the current design. Aim to make Wawona.io among the fastest sites by 2028, with independently reproducible cross-site comparisons instead of unsupported world-record claims. Include live navigation on wawona.io and repo.wawona.io, and compare against aspauldingcode.com under identical cache and network conditions. Separate actual cold load, warm navigation, prefetched interaction and render latency. Preserve visual character and usefulness on both sites. Reuse this document, not increasingly elaborate one-off prompts.

**The guiding question:** can someone understand, navigate and trust Wawona.io without friction, on the device and browser they already use?
