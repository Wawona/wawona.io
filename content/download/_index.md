+++
title = "Download"
description = "Download Wawona for macOS, Linux, Android, and the iOS family (.ipa, .tipa, rootless/rootful .deb)"
aliases = ["downloads", "downloads/"]
+++

Wawona for macOS, Linux, Android, and the iOS family. Store builds (App Store Connect, Play) and GitHub Release assets land here as they ship. `/downloads/` redirects to this page.

**Beta testing:** Find TestFlight and Play beta links on the [Wawona Discord](https://discord.gg/wHVSV52uw5). Play: internal (CI), Closed Alpha (interim external), then Open testing opt-in when production access is granted.

### Store vs GitHub vs jailbreak

| Channel | Platforms | Floor |
|---------|-----------|-------|
| App Store / TestFlight | iOS family (store IPA) | Exact store min OS (17.0 today). Not iOS 13/14 |
| Google Play | Android | Play Mode A |
| GitHub Release | macOS DMG, iOS IPA, Android APK, Linux AppImage | CalVer names on tag `v*` |
| [repo.wawona.io](https://repo.wawona.io/) | TrollStore `.tipa`, Sileo `.deb` | **iOS 13.0 through latest (27)** |

### iOS package picker

On the iOS card, choose the install flavor (GitHub Release names):

| Flavor | File | Who |
|--------|------|-----|
| Mode A sideload | `Wawona-{calver}-iOS-arm64.ipa` | Sideload without TrollStore / jailbreak. No JIT, no IOMFB, no Desktop, no Swinging Bridge |
| TrollStore | `Wawona-{calver}-iOS-arm64.tipa` | JIT + IOMobileFramebuffer Desktop/LockScreen in-app. **No** Swinging Bridge. iOS 13+ via repo when ASC floor is higher |
| Sileo rootless | `Wawona-{calver}-iOS-arm64-rootless.deb` | Full Mode B (`/var/jb`). Swinging Bridge + host APT + ElleKit |
| Sileo rootful | `Wawona-{calver}-iOS-arm64-rootful.deb` | Full Mode B (prefix `/`). Same Mode B class as rootless |

App Store / TestFlight builds stay Mode A only and are not these GitHub assets. Jailbreak users add `https://repo.wawona.io/` in Sileo for iOS 13 through 27. Details: [Mode A and Mode B](@/docs/user/mode-a-b.md). Naming: [Prebuilt binary naming](@/docs/contributor/prebuilt-naming.md).

Something broken after install? [Report a bug](@/docs/user/reporting-bugs.md). TestFlight testers: send Beta Feedback in the TestFlight app, and paste copied logs on GitHub.

{{ download_cards() }}
