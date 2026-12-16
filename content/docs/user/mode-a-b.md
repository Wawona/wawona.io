+++
aliases = ["docs/mode-a-b", "docs/mode-b", "docs/trollstore", "docs/sileo-mode-b"]
title = "Mode A and Mode B"
description = "Store builds vs privileged builds, and what each allows."
weight = 4
date = 2026-12-07

+++

Wawona has two privilege classes.

**Mode A** is what ships in the App Store, TestFlight, and Play Store. It stays inside store rules.

**Mode B** is for TrollStore sideload, jailbroken installs from [repo.wawona.io](https://repo.wawona.io/), SIP-off Mac Desktop, and root Android. Mode B never ships inside a store binary.

## iOS / iPadOS channels

| Channel | How you get it | Extra vs store |
|--|--|--|
| **App Store / TestFlight** | Apple | Mode A only |
| **TrollStore** | `.tipa` from [Download](/download/) | Privileged present / Desktop path |
| **Jailbreak packages** | [repo.wawona.io](https://repo.wawona.io/) | Full Mode B: Desktop, LockScreen, Swinging Bridge, host packages |

Store copy never mentions TrollStore, jailbreak, or JIT. This site and the package host may.

## Quick matrix

| | Mode A | Mode B |
|--|--|--|
| Who | App Store, TestFlight, Play | TrollStore / jailbreak / SIP-off Mac / root Android |
| Desktop / LockScreen (iOS) | No | Yes (tipa and/or jailbreak) |
| Swinging Bridge (iOS) | No | Jailbreak packages only |
| Optional packages | No | [repo.wawona.io](https://repo.wawona.io/) |

## Related

- [Packages](@/docs/user/packages.md)
- [Desktop](@/docs/user/desktop.md)
- [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md)
- [Which build do I need?](@/docs/user/which-build.md)
