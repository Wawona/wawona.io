+++
aliases = ["docs/mode-a-b", "docs/mode-b", "docs/trollstore", "docs/sileo-mode-b"]
title = "Mode A and Mode B"
description = "Store builds vs privileged builds, and what each allows."
weight = 4
date = 2026-12-07

+++

Wawona distinguishes ordinary application distribution from privileged research builds. Distribution eligibility is not a guarantee that a feature or release is available.

- **Mode A:** ordinary applications intended to follow the host operating system and store rules.
- **Mode B:** separate privileged or experimental paths, where the host and distribution channel allow them. Not part of the ordinary store application.

## iOS / iPadOS channels

| Channel | Intended use |
|---|---|
| App Store and TestFlight | Ordinary Exact-based application. Current development policy sets the minimum iOS version at 17.0. |
| TrollStore and jailbreak packages | Separate privileged packaging paths. The current engineering target is iOS 13 through 27, where the device and installation method permit it. |

These are [development distribution targets](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/docs/agent-rules/wawona-ship-channels.md), not claims that binaries are published or tested across every version.

## Quick matrix

Ordinary applications do not require privileged desktop or lock-screen replacement. Those experiments and the proposed Swinging Bridge have separate feature and device gates. Review the [platform evidence atlas](/compatibility/) for what has been demonstrated.

## Related

- [Which build do I need?](@/docs/user/which-build.md)
- [Download](/download/) and [jailbreak package repository](https://repo.wawona.io/)
- [Desktop research](@/docs/user/desktop.md)
- [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md)
