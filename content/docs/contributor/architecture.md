+++
aliases = ["docs/architecture"]
title = "Architecture"
description = "Rust compositor, native hosts, userspace DRM. Not UniFFI-only."
weight = 20
date = 2026-08-25

+++

Mission: **run any desktop software, on any platform, natively.** Canonical: [wawona-mission-and-architecture.md](https://github.com/Wawona/Wawona/blob/development/docs/wawona-mission-and-architecture.md).

Wawona is an L4 app: a Rust Wayland compositor plus native frontends. It does not assume a host compositor or a kernel DRM device.

## Layout

| Path | Owns |
|------|------|
| `src/core` | Protocols, surfaces, windows, input, scene |
| `src/ffi` | UniFFI + `WWNCore*` C poll ABI (Swift/JNI call it) |
| `src/domain` | Product policy (profiles, prefs, Darwin CLI, catalog, caps, launch) |
| `src/platform/android` | JNI glue |
| `src/linux` | GTK UI |
| Exact `apps/wawona` | Product Machines / Settings Contract chrome + Present NativeView |
| `Sources/WawonaModel` | Thin Swift wrap (`WawonaDomainBridge`). Schema is Rust |
| `Sources/WawonaUI` | Dual-run / quarantine SwiftUI (Exact is the ship chrome) |
| `Sources/WawonaWatch` | watchOS companion (Exact `--watchos` follow-on) |
| `Sources/WawonaApple` | Apple framework glue (Metal, seat, lifecycle, runners). No ObjC classes |

Product ship is Exact + `libwawona` via `cargo xtask`. Apple languages stay
Rust + Swift. No Objective-C product classes.

Layout rules: [2026-SOURCE-LAYOUT-RULES.md](https://github.com/Wawona/Wawona/blob/development/docs/2026-SOURCE-LAYOUT-RULES.md).

## Delivery

Clients arrive as **native ports**, **containers**, or **VM / remote over waypipe-rs 0.11.0**. Graphics go through `iLand` userspace DRM/KMS/GBM ([iland](@/docs/contributor/iland.md)): never a real `/dev/dri`. Classic Desktop Replacement maps that KMS path to fullscreen Metal with WindowServer down.

Do not hand-count Wayland globals. See the generated [Protocols](@/docs/contributor/protocols.md) page.
