+++
aliases = ["docs/which-build"]
title = "Which build do I need?"
description = "Pick the right Wawona file for your device."
weight = 4
date = 2026-12-07

+++

Start at [Download](/download/). Choose an artifact published for your operating system, device architecture and installation method. If none is listed, check the [platform evidence atlas](/compatibility/) for work in progress rather than assuming a build is available.

| Installation method | Format to look for, when published |
|---|---|
| Apple Silicon Mac | .dmg macOS disk image |
| Apple App Store or TestFlight | Official store listing or beta invitation |
| Apple sideloading | .ipa application archive, if your installation method supports it |
| TrollStore or jailbreak | Compatible .tipa or .deb package; see [package repository](https://repo.wawona.io/) |
| Android | Google Play listing or a compatible .apk file (Android application package) |
| Linux | Matching architecture and .AppImage, where published |
| Other hosts and devices | The relevant host's distribution channel when verified and published |

An Android App Bundle (.aab) is a store upload format, not a direct Android installer. See [Mode A and Mode B](@/docs/user/mode-a-b.md) for Apple version and privilege policy. A filename example is not evidence of a released build.
