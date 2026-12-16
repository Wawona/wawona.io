+++
aliases = ["docs/architecture", "docs/artcraft-wasm", "docs/contributor/artcraft-wasm", "docs/artcraft-crafting-apps", "docs/wayland-wasm", "docs/contributor/wayland-wasm", "docs/wasm-host-abi", "docs/contributor/wasm-host-abi", "docs/wasm-wayland", "docs/relay-wasm-abi"]
title = "Architecture"
description = "How Wawona fits together."
weight = 5
date = 2026-12-07

+++

## One job

Wawona shows Linux Wayland apps on your device. Exact draws Machines and Settings. Guests attach over `wawona-bridge`.

```text
Linux guest / remote
        │  wawona-bridge
        ▼
Wawona compositor (Rust)
        │
        ▼
Exact UI (Machines / Settings / Present)
```

## Layers

| Layer | Owner |
|---|---|
| Product rules and saved Machines | Rust |
| Screen layout | Exact Contract |
| Native look and feel | Exact host for that device |
| Drawing the Linux frame | Compositor + host present path |

## Graphics

Current Apple systems use KosmicKrisp. Older Apple systems use MoltenVK. OpenGL rides Vulkan. Users do not pick a driver.

## Out of scope

Wawona does not ship an in-app VM engine, container engine, or portable bytecode runtime. Guests stay external.

See [Repo layout](@/docs/contributor/dag.md) and [Platforms](@/docs/user/platforms.md).
