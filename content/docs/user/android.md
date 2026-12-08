+++
aliases = ["docs/android"]
title = "Android"
description = "Using Wawona on Android."
weight = 7
date = 2026-11-14

+++

Android is a first-class host: Exact Machines chrome, JNI to the Rust compositor, AHardwareBuffer present. Product builds use `cargo xtask build|archive android` (Exact host). Root Gradle Compose is retired.

## SSH and waypipe

Android uses **OpenSSH portable** (`libssh_bin.so` / keygen / scp) from `wwn-ssh`. Apple mobile uses libssh2.

## Graphics

Runtime-only. System Vulkan or SwiftShader. Direct kernel DRM/KGSL ICDs are **forbidden**. No `/dev/kgsl`.

## Desktop / LockScreen (planned)

Coming soon. Default Home App + LockScreen APIs. **no root required**, no fallback tier. Not the same as [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md).

See [Desktop and LockScreen](@/docs/user/desktop.md).

## Wawona Swinging Bridge (planned)

Separate app bridge for Android apps on Wayland. Mode A for Play-shaped builds; Mode B only outside Play requirements. See [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md).

## Guests

Use an external guest (or remote) and attach over the bridge. Wawona does not ship its own VM or container engine. See [Machines](@/docs/user/machines.md).

## Packages

[repo.wawona.io](https://repo.wawona.io/) is **Sileo / jailbroken iOS only**. It does not publish Termux or Android APT packages. Play / store Android Wawona does not use that APT tree. See [Packages](@/docs/user/packages.md).

See [Platforms](@/docs/user/platforms.md).

