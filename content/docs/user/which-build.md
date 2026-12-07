+++
aliases = ["docs/which-build", "docs/download-channels"]
title = "Which build do I need?"
description = "Store, GitHub, and jailbreak channels. iOS .ipa, .tipa, and Sileo .deb flavors."
weight = 2
date = 2026-12-07

+++

Pick a channel by how you install Wawona. The [Download](@/download/_index.md) page is for the survey and the binaries. Privilege detail lives in [Mode A and Mode B](@/docs/user/mode-a-b.md). Filename rules: [Prebuilt binary naming](@/docs/contributor/prebuilt-naming.md).

## Beta testing

Find TestFlight and Play beta links on the [Wawona Discord](https://discord.gg/wHVSV52uw5). Play: internal (CI), Closed Alpha (interim external), then Open testing opt-in when production access is granted.

## Store vs GitHub vs jailbreak

| Channel | Platforms | Floor |
|---------|-----------|-------|
| App Store / TestFlight | iOS family (store IPA) | Exact store min OS (17.0 today). Not iOS 13/14 |
| Google Play | Android | Play Mode A |
| GitHub Release | macOS DMG, iOS IPA, Android APK, Linux AppImage | CalVer names on tag `v*` |
| [repo.wawona.io](https://repo.wawona.io/) | TrollStore `.tipa`, Sileo `.deb` | **iOS 13.0 through latest (27)** |

## iOS package flavors

On the iOS Download card, choose the install flavor (GitHub Release names):

| Flavor | File | Who |
|--------|------|-----|
| Mode A sideload | `Wawona-{calver}-iOS-arm64.ipa` | Sideload without TrollStore / jailbreak. No JIT, no IOMFB, no Desktop, no Swinging Bridge |
| TrollStore | `Wawona-{calver}-iOS-arm64.tipa` | JIT + IOMobileFramebuffer Desktop/LockScreen in-app. **No** Swinging Bridge. iOS 13+ via repo when ASC floor is higher |
| Sileo rootless | `Wawona-{calver}-iOS-arm64-rootless.deb` | Full Mode B (`/var/jb`). Swinging Bridge + host APT + ElleKit |
| Sileo rootful | `Wawona-{calver}-iOS-arm64-rootful.deb` | Full Mode B (prefix `/`). Same Mode B class as rootless |

App Store / TestFlight builds stay Mode A only and are not these GitHub assets. Jailbreak users add `https://repo.wawona.io/` in Sileo for iOS 13 through 27.

## Something broken after install?

[Report a bug](@/docs/user/reporting-bugs.md). TestFlight testers: send Beta Feedback in the TestFlight app, and paste copied logs on GitHub.
