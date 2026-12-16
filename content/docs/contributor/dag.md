+++
aliases = ["docs/dag", "docs/repo-layout"]
title = "Repo layout"
description = "How Wawona and sibling projects fit together."
weight = 2
date = 2026-12-07

+++

Wawona builds with `cargo xtask` and Exact. Sibling projects provide graphics and optional packages.

```text
wwn-toolchain     shared low-level libraries
iLand             graphics helpers for Apple and Android
repo.wawona.io    jailbreak packages
Wawona            compositor + Exact Machines UI
```

## Rules of thumb

- **Wawona** owns the compositor and Machines product.
- **iLand** owns present helpers. Do not move that work into the toolchain.
- **repo.wawona.io** publishes jailbreak packages only.
- Guests stay external. Do not add an in-app VM, container, or bytecode runtime as Machines product.

See [Architecture](@/docs/contributor/architecture.md).
