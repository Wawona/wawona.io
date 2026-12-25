# Documentation factual audit, 2026-12-25 (UTC)

Internal engineering report, not public Zola content. Baseline: site master [4edabfaa](https://github.com/Wawona/wawona.io/tree/4edabfaa0bc0cd178ef43cf9091679fd64a2e272). Source snapshots: [Wawona development 353ce5a](https://github.com/Wawona/Wawona/tree/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1), [Wawona master dd74556](https://github.com/Wawona/Wawona/tree/dd745564ffe4e28628c9cf2525c620bcfd4ebed5), [North Star proposal at 52c1aac](https://github.com/Wawona/Wawona/blob/52c1aac476ed083049fb2110fd016da88915b2f0/NORTH_STAR.md). Exact UI 3 product work [#257](https://github.com/Wawona/Wawona/pull/257), Windows [#256](https://github.com/Wawona/Wawona/pull/256), Linux [#258](https://github.com/Wawona/Wawona/pull/258) and [Exact #3](https://github.com/Wawona/exact/pull/3) are ongoing at review, not established releases.

Owner correction: neither Weston nor Niri is bundled; ordinarily a remote environment uses Secure Shell (SSH) and Wawona Bridge, or Wayland software runs natively where the platform supports it. [Host/bridge and graphics engineering policy](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/docs/agent-rules/wawona-host-wayland.md), [distribution policy](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/docs/agent-rules/wawona-ship-channels.md), [platform registry](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/platforms.json) are source policy rather than proof of every host's capabilities. Use the [platform atlas](https://wawona.io/compatibility/) and [protocol atlas](https://wawona.io/compatibility/protocols/) to distinguish proof types.

## Inventory and criteria

All 31 Markdown source files reviewed: 28 rendered documentation articles and one rendered hub, plus two intentionally nonrendered section indices. Sitemap has 29 docs URLs, 57 total. All 28 FAQ answers reviewed separately.

Manual editorial scoring (not an AI detector or formula): for each audience, five categories at 0-2 points each: clear purpose, explained terms, actionable specificity, concise natural writing and organization/navigation. Intended-reader score accounts for specialist audiences; newcomer score asks whether someone without project knowledge could follow the page. Baseline average 5.38/10 intended reader, 3.52/10 newcomer across 29 rendered pages.

P0 = materially misleading or unsafe; P1 = substantive stale, unsupported or ambiguous information; P2 = mostly valid with editorial or maintenance work (not proof that everything is current). Docs: P0 7, P1 18, P2 4. FAQ: P0 6, P1 13, P2 9. No em dashes in audited docs or FAQ. Internal jargon ("keep-set", "Machines north star", "store-strict") and undefined acronyms reduce human comprehension but do not prove AI authorship.

## Per-page baseline findings

Sources here identify line numbers at site baseline, not at the rewritten revision. Scores remain baseline editorial estimates.

| Relative to content/docs | Severity | Intended / newcomer | Finding |
|---|---|---:|---|
| _index.md | P2 | 7/6 | Hub L8-10 lacks onboarding pathways, download and atlas links. |
| user/android.md | P1 | 5/3 | L12-18 old bundled wwn-ssh/OpenSSH and SwiftShader; JNI/AHB and input claims need per-host proof. |
| user/desktop.md | P0 | 4/2 | L11-125 risky disabling SIP and unloading WindowServer, contradicted readiness; no current proof. Quarantine as research. |
| user/getting-started.md | P1 | 6/5 | L10-26 blanket first-run expectation and missing actual guest setup/pairing. |
| user/graphics.md | P0 | 5/3 | L18-30 ANGLE and selectable driver conflict with forced Vulkan/Zink policy. |
| user/keyboard.md | P1 | 5/3 | L10-50 unexplained IME/i18n/l10n and blanket live layout claims; development keyboard-layouts doc has outstanding work. |
| user/machines.md | P1 | 7/6 | L10-30 distinguish SSH transport and actual guest setup/verified controls. |
| user/macos.md | P0 | 5/3 | L15-35 Flake, old single-window description, unverified privileged operation. |
| user/mode-a-b.md | P0 | 4/3 | L12-33 release channels conflated with implemented features. |
| user/packages.md | P1 | 6/5 | L10-29 actual package manifest and device support not established; retain legacy WASM/WPM aliases. |
| user/platforms.md | P0 | 6/4 | L10-26 target scope mistaken for shipped support; incomplete platform registry. |
| user/reporting-bugs.md | P2 | 8/6 | L20-47 review private details before sending logs; provide manual report alternative and version-specific UI evidence. |
| user/settings.md | P0 | 4/3 | L14-100 stale graphics picker, shell storage/reset, display backend, broad HDR/decoration and Watch UI claims. |
| user/shell.md | P2 | 5/4 | L8-12 correctly retired; remove internal jargon and redirect. |
| user/swinging-bridge.md | P1 | 4/3 | L10-39 correctly planned but obsolete wwn-waypipe and contradictory enabled-out-of-box language. |
| user/usage.md | P1 | 5/4 | L14-35 direct-touch assumptions, obsolete display backend, unverified Linux availability. |
| user/waypipe.md | P2 | 6/5 | L8-12 correctly not required; historical link and practical Bridge alternative. |
| user/which-build.md | P0 | 5/3 | L10-24 installer formats confused with actual store availability; missing artifact proof. |
| contributor/architecture.md | P1 | 6/4 | L10-31 distinguish Exact application interface from Rust client compositor; branch-specific pins. |
| contributor/ci.md | P1 | 5/3 | L15 absent nix.yml/wlcs.yml; current host-wayland.yml, product-build.yml, wayland-conformance.yml, packages.yml. |
| contributor/compilation.md | P1 | 6/3 | L9-38 legacy Exact build commands, current Exact3 work, host-specific tools and evidence must be distinguished. |
| contributor/dag.md | P1 | 4/2 | L13 retired wwn-toolchain, missing Exact, Ports, bridge and guest-agent boundaries. |
| contributor/debugging.md | P1 | 6/3 | L10-22 no universal agent-device runtime coverage; platform-specific proof needed. |
| contributor/linux-dmabuf.md | P1 | 5/2 | L11-50 useful negative-test criteria but incomplete host scope, obsolete Waypipe baseline; DMA-BUF proof per host. |
| contributor/nested-compositors.md | P1 | 5/3 | L10-14 guest software differs from bundled product; ANGLE baseline obsolete. |
| contributor/porting.md | P1 | 5/3 | L10-18 obsolete Waypipe/ANGLE baseline; link native Ports, Bridge, per-host capabilities. |
| contributor/prebuilt-naming.md | P1 | 7/4 | L54 Nix AAB renaming obsolete; filenames are examples, not releases. |
| contributor/protocols.md | P1 | 6/2 | L10/30 mislabels development-equivalent catalog as master. All 158 compared name/version/status rows match development (156 advertised / 158 tracked); master is 166 / 168. Generated document requires pinned revision/profile, not hand edits. |
| contributor/wwn-mcp.md | P1 | 4/2 | L12-21 obsolete mandatory Nix installer; native scripts/install-wwn-mcp.sh exists. Explain MCP/RAG/stdio. |

Non-rendered user/_index.md and contributor/_index.md are intentional section definitions, not missing articles.

## All FAQ answers at baseline

| Anchor | Severity | Finding |
|---|---|---|
| who-founded | P2 | Founder correct; qualify About control by version. |
| what-is-a-machine | P1 | Differentiate SSH transport and guest types. |
| swinging-bridge | P1 | Planned, not "coming soon" without schedule. |
| ios-supported-versions | P0 | L389-404 store floor 13 contradicts policy 17; separate jailbreak target. |
| platforms-gates | P0 | L424-426 incomplete scope and misleading availability. |
| weston-and-niri | P0 | L446 owner confirms neither ships bundled. |
| protocol-support | P1 | L466 catalog differs from per-platform verification. |
| when-desktop | P0 | L489 unverified "already works"; optional research. |
| vms-containers | P2 | Correct external product distinction; qualify examples. |
| when-releases | P1 | L529 CI event does not establish store delivery. |
| pre-built-binaries | P1 | L552 link actual downloadable assets and channel scope. |
| local-shell | P2 | Correct retirement, remove shorthand. |
| where-packages | P1 | L592 catalog contents require package-list evidence. |
| where-donate | P2 | No material contradiction identified. |
| intel-macs | P2 | Clarify architecture and host requirements. |
| why-choose-wawona | P0 | L655 unqualified platform availability and Weston/Niri sessions. |
| why-macos | P1 | L675 outdated single-window and experimental host availability. |
| why-donate | P2 | No material contradiction identified. |
| why-nix | P2 | Historical anchor, current answer; keep compatibility. |
| desktop-replacement | P0 | L738 unverified privileged instructions. |
| fedora-waypipe | P1 | L758-764 correctly Bridge, but missing actual guest-agent setup; old UI/settings. |
| report-a-bug | P1 | L784 platform-specific control availability and privacy review. |
| port-linux-software | P1 | L804 remote guest connection is not porting software. |
| contribute-protocols | P1 | L824 absent scripts/gen-protocol-status.sh; canonical cargo xtask gen protocol-status. |
| test-locally | P2 | Branch-specific setup and runtime proof. |
| nix-build-time | P2 | Historical anchor only; avoid unsupported time guarantees. |
| storage-space | P1 | L884 stale ANGLE/SwiftShader example. |
| ios-signing | P1 | L904 incomplete or stale .envrc/scheme instructions; pin supported build path. |

## Staged remediation

This PR addresses seven P0 articles, six P0 FAQ answers, and the owner-confirmed false bundled-Weston caption in the historical gallery; all existing slugs, aliases and anchors remain. Historic privileged technical notes remain accessible at the audited revision, explicitly labeled as unsafe to treat as current setup instructions. Current development version floor is not a binary receipt. All other corrections are staged, not silently claimed done.

Next:
1. Verify and document one end-to-end onboarding path per host, including confirmed guest-agent installation and pairing, errors, and actual UI. Avoid unsupported platform claims.
2. Reconcile graphics/input/machine/architecture/settings docs against exact pinned production and PR source with device receipts. Native ports and remote guest software are different.
3. Regenerate protocol catalog from a named branch, SHA and profile; link the per-host atlas and actual capability evidence. Rework CI/build/MCP documents with existing workflows and commands.
4. Audit release manifests, package repository, distribution and signing from actual artifacts, not implied automation. Remove stale Nix/Waypipe references or explicitly label historic.
5. Replace duplicated facts with canonical evidence and short links. Define reader-facing acronyms once per page; keep technical implementation detail in contributor docs. Preserve old URLs including FAQ and legacy article aliases.
6. Use CI quality gates for stale links, broken anchors, outdated source references, unsupported claims and evidence freshness. Separate automated mechanical checks from human factual/UX review.

## Combined acceptance check

Rechecked against website master 596d9e9 (compatibility atlas route migration) and the merged documentation grader 1b1c7fc. All public evidence links now target /compatibility/ and /compatibility/protocols/. The grader's objective findings decreased from 158 to 111, and its mean machine lint score increased from 89.1 to 91.9. There are no new or worsened objective findings against the merged base, and 10 grader tests pass. Zola builds 47 pages and 9 sections. All 362 baseline IDs on the nine changed public pages are preserved; 446 local links/anchors were checked and the HTML file inventory is identical. The historical Nested Weston screenshot is retained, without implying bundled Weston.
