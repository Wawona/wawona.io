+++
title = "Introducing Wawona: a nested Wayland compositor for macOS"
description = "Native Wayland on Mac, iPhone, iPad, and more. Guests stay external; Wawona presents their windows."
date = 2026-02-22
updated = 2026-12-16
[extra]
author = "The Wawona Team"
+++

**Correction (2026-12-07).** This post is the Feb 2026 intro. Today Wawona is a host Wayland compositor for the full Apple family plus Android, Linux, and more. Guests stay external (Apple Container, UTM, Colima, SSH). Machines Start / Stop / Focus open the bridge. Classic Desktop Replacement exists on the Mac desktop-host build; LockScreen and Android Home are still coming. iOS Desktop ships only outside the App Store. Builds use `cargo xtask` and Exact. See [docs](/docs/) and [FAQ](/faq/).

Wawona is a native Wayland compositor for Mac, iPhone, iPad, Apple Watch, Apple TV, visionOS, Android, and Linux. The compositor talks Wayland. The pixels go out through Metal, Vulkan, or a simple software path.

## Why

On a Mac, the usual way to run Wayland apps was a heavy guest or a slow emulator. Wawona implements the compositor in Rust and draws with the platform GPU APIs, so a Linux Wayland app can show up as a native window. You still run the guest yourself. Wawona shows its windows.

## How it is built

### Rust core

One backend owns protocol state, surfaces, and input. Host UI uses Exact. The compositor poll bridge stays `WWNCore*` called from the host paint layer.

### Native graphics

Wawona presents on the host GPU path. Apple GPU targets use Metal (IOSurface). Android uses AHardwareBuffer. watchOS has no public Metal. tvOS GPU is available through ANGLE and MoltenVK to Metal.

## Try it

CalVer builds: [Download](/download/), TestFlight via Discord, or GitHub `v*` assets. Start with the [docs](/docs/getting-started/) or the [FAQ](/faq/).
