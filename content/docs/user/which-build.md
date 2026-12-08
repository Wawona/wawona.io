+++
aliases = ["docs/which-build"]
title = "Which build do I need?"
description = "Pick the right Wawona file for your device."
weight = 4
date = 2026-12-07

+++

Release names look like `Wawona-{date}-{platform}-{arch}.{ext}`. Store uploads add a build number before the extension.

| You have | Take |
|---|---|
| Mac (Apple silicon) | `Wawona-{date}-macOS-arm64.dmg` |
| iPhone / iPad (App Store / TestFlight) | store IPA, or the App Store control on [Download](/download/) |
| iPhone / iPad sideload | `.ipa` from [Download](/download/) |
| iPhone / iPad with TrollStore | `.tipa` from [Download](/download/) |
| iPhone / iPad jailbreak | packages from [repo.wawona.io](https://repo.wawona.io/) |
| Android (Play) | AAB / APK from the store beta |
| Linux | `Wawona-{date}-Linux-{arch}.AppImage` |
| Windows | when that host ships |
| Web | when that host ships |

Mac builds are not limited by Mac App Store feature rules.
