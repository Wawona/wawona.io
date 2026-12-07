+++
aliases = ["docs/getting-started"]
title = "Getting Started"
description = "Install Wawona from Download, TestFlight, or Discord. Build from source if you need to."
weight = 1
date = 2026-08-13

+++

Wawona is a native Wayland compositor. You do not need Nix to run a binary.

Versioning is CalVer `YY.M.D` (see GitHub tags like `v26.8.12`). Older 0.x marketing versions are retired.

macOS is not a store feature target. Do not wait for a Mac store listing.

{{ screenshot(id="machines-macos", margin_top="1.25rem") }}

## Get a build

1. **[Download](/download/)** for GitHub assets when a `v*` tag ships. Unsure which flavor: [Which build do I need?](@/docs/user/which-build.md). Developer names: [Prebuilt binary naming](@/docs/contributor/prebuilt-naming.md).
2. **TestFlight / Play beta**. Find testing links on the [Wawona Discord](https://discord.gg/wHVSV52uw5). Play ships **internal** (CI smoke) on every green `master` tip. **Closed Alpha** is the interim external channel while Open testing waits on Play production access. When Open testing is live, Discord carries the public opt-in link. Store filenames include the build number; see the naming doc.
3. Apple family schemes exist for iOS, iPadOS, tvOS, watchOS, and visionOS. Android and Linux too.

{{ screenshot(id="machines-ipados", margin_top="1.25rem") }}

{{ screenshot(id="machines-visionos", margin_top="1.25rem") }}

## First run

Open Wawona. Create or pick a **Machine**. Start it. Use **Focus** to show the compositor.

Before tapping Weston panel icons or nested clients, set **Touch Input Type** to Multi-Touch (iOS family) or turn **Touchpad Mode** off (Android). See [Usage](@/docs/user/usage.md). Typing follows the host keyboard and IME. There is no layout picker. See [Keyboard and IME](@/docs/user/keyboard.md).

## Extra software

Two catalogs. Pick a lane at [repo.wawona.io/search](https://repo.wawona.io/search/).

- **App Store / Play:** search wasm, then `wpm install` in the Wawona shell. Wasm only.
- **Jailbroken iOS:** add `https://repo.wawona.io/` in Sileo (rootless and rootful).
- **Sideloaded Android:** add the same URL in Termux `apt`. Termux is not jailbreak and not Play.

See [Packages](@/docs/user/packages.md).

## Build from source

Contributors: [Compilation](@/docs/contributor/compilation.md), [Nix](@/docs/contributor/nix-build-system.md), [reproducible direnv + Nix](@/docs/contributor/direnv-nix.md), and [AI + MCP](@/docs/contributor/wwn-mcp.md). You need a sibling Exact checkout + Bun, Xcode 27 on Apple (SDK only), NDK for Android Exact host, and local signing inputs in ignored `.envrc.local` for device IPA.

```bash
cargo xtask deps get macosx iphonesimulator android
cargo xtask build macos
cargo xtask build ios
cargo xtask build android
nix build .#wawona-linux   # on Linux
```

Product iOS floor is Exact **17.0**. Tip for Appium / agent-device:
`eval "$(WAWONA_TEST_REBUILD=1 cargo xtask tip macos)"`.

## Report a bug

If a machine does nothing after Start, copy logs from **Settings → About** and open a GitHub issue. See [Report a bug](@/docs/user/reporting-bugs.md).
