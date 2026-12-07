+++
aliases = ["docs/compilation"]
title = "Compilation"
description = "Exact bun hosts plus cargo xtask. Dependency slices. No Wawona.xcodeproj."
weight = 25
date = 2026-11-14

+++

Product Apple and Android apps build through **Exact** bun hosts plus
`cargo xtask`. There is no committed `Wawona.xcodeproj` and no root Gradle
product project. Darwin still needs Xcode 27 (SDK, `swiftc`, `codesign`).
Android still needs the NDK/SDK Exact's host uses.

Cross-compiled C libraries and vendored crates arrive as prebuilt slices in
`.deps/`. `cargo xtask` stages `libwawona` and sets `WAWONA_LINK_ARGS` for
Exact's module link. Nix builds those slices in CI and builds Linux.

Layers: [Nix build system](@/docs/contributor/nix-build-system.md).
Repo guide: [compilation.md](https://github.com/Wawona/Wawona/blob/development/docs/compilation.md).

## Daily loop

```bash
# Sibling Exact checkout (or EXACT_ROOT=…).
cargo xtask deps get macosx iphonesimulator android

cargo xtask build macos
cargo xtask build ios
# Device IPA for Fastlane:
cargo xtask archive ios   # EXACT_IDENTITY + EXACT_PROFILE, or unsigned

eval "$(WAWONA_TEST_REBUILD=1 cargo xtask tip macos)"
```

Exact dogfood without xtask:

```bash
cd ../exact
EXACT_APP_DIR=apps/wawona bun host/apple/build.mjs --ios wawona-apple --no-install
EXACT_IDENTITY=… EXACT_PROFILE=… bun host/apple/build.mjs --device wawona-apple --archive /tmp/Wawona.ipa
```

## Ship

Fastlane `ios beta` / `release` call `gym_ipa` → `cargo xtask archive`
(Exact IPA), then ASC asserts and Pilot / deliver. Watch companion is
skipped (`WAWONA_SKIP_WATCH=1`) until Exact embeds `--watchos`.

Android Play: `cargo xtask archive android` → Exact AAB → Fastlane upload.

## Linux

```bash
nix build .#wawona-linux .#wawona-appimage   # on Linux
nix run .#terminal
```

## Requirements

- Apple Silicon Mac on macOS 27, Xcode 27 (SDK 27)
- Sibling Exact checkout with Bun
- Rust from `rust-toolchain.toml`
- Product Exact iOS floor **17.0** (Exact `host.ios.minimumOS`)
- Store bundle id `com.aspauldingcode.Wawona`
- `TEAM_ID` / match profiles for device archive
- Nix for `--nix` slices and Linux

## Exact Present

Exact `apps/wawona/modules/apple/Present.swift` registers `wayland-present`.
Contract Focus/Start mounts it (`testId="wwn.compositor.surface"`).
`libwawona` links when `WAWONA_LINK_ARGS` is set.

## Retired

- `Wawona.xcodeproj` / XcodeGen
- Root Gradle / `android/app` Compose product host
- Opening Xcode or Android Studio as the product authoring surface

## Local before CI

Gate queues are long. For link flags, second Rust staticlibs, flake bumps, or
`Cargo.lock` skew: prove with `cargo xtask build` / Exact `build.mjs` **before**
pushing `development`. Parse-only eval is not a link test.

FlakeHub cache: `determinate-nixd login`.

## Install and updates (desktop-host)

`cargo xtask install` (or the desktop-host install path) syncs the macOS app,
LaunchAgents, and Mode B helper + dylib + sudoers. Administrator once. Does
**not** Take Over. Does **not** touch `watchdogd` / IOWatchdog.

User-facing notes: [Desktop and LockScreen](@/docs/user/desktop.md#install-and-updates-helper-dylib).
