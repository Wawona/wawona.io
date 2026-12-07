+++
aliases = ["docs/nix-build-system"]
title = "Nix Build System"
description = "L0 substrate, L1 graphics, Exact product hosts, FlakeHub. Libs are not in this repo."
weight = 26
date = 2026-11-14

+++

Library recipes do **not** live in `Wawona/dependencies/libs/`. Substrate is
`wwn-toolchain`. GLES/Vulkan ICDs are `iLand`. Wawona merges registries upward.

```
Layer 3  Exact bun hosts (cargo xtask) + Linux AppImage
Layer 2  Rust backend (libwawona) into .build/backend
Layer 1  Native libs from wwn-* / iLand flake inputs (slices in .deps)
```

Product Apple/Android apps are Exact (`apps/wawona`), not a committed
`Wawona.xcodeproj` or root Gradle project. See
[Compilation](@/docs/contributor/compilation.md).

Inputs: [Repo DAG](@/docs/contributor/dag.md). `follows` keep the graph acyclic.

macOS waypipe is a real backend (IOSurface/Mach). Do not document it as missing.

Binary cache: org FlakeHub cache after `determinate-nixd login`.
