+++
aliases = ["docs/compilation", "docs/nix-build-system", "docs/contributor/nix-build-system", "docs/direnv-nix", "docs/contributor/direnv-nix"]
title = "Compilation"
description = "Build Wawona with cargo xtask and Exact."
weight = 10
date = 2026-12-07

+++

## You need

- A sibling Exact checkout (or `EXACT_ROOT`)
- Bun for Exact hosts
- Rust for `cargo xtask`
- Xcode 27 on Mac for Apple builds
- Android NDK for Android / Wear builds

## Commands

```bash
cargo xtask deps get macosx iphonesimulator android
cargo xtask build macos
cargo xtask build ios
cargo xtask build android
eval "$(WAWONA_TEST_REBUILD=1 cargo xtask tip macos)"
cargo xtask package appimage
```

Exact direct (optional):

```bash
cd ../exact && bun host/apple/build.mjs --ios wawona-apple
```

## Do not

- Use `/Applications/Wawona.app` to prove a UI fix
- Treat a stale tip as fresh after Source edits
