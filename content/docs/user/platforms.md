+++
aliases = ["docs/platforms"]
title = "Platforms"
description = "Target operating systems, device capabilities and evidence."
weight = 3
date = 2026-12-07

+++

Wawona aims to bring Wayland software into the native windows and scenes of many operating systems. Its shared Exact UI (user interface) and Rust compositor have separate platform acceptance tests.

## Matrix

The [platform evidence atlas](/compatibility/) lists every target, its current state, test receipts and open work. The [protocol atlas](/compatibility/protocols/) shows support for individual Wayland interfaces by host.

A planned target is not a released product. A successful build does not establish that native interface rendering, input, graphics acceleration or window integration works. Device capabilities and operating system restrictions vary, even within one platform. The [North Star engineering proposal](https://github.com/Wawona/Wawona/pull/259) explains these product standards; proposed standards are not themselves test evidence.

## What Machines are for

Machine profiles connect to external or remote environments over Wawona Bridge, typically using Secure Shell (SSH). Wawona does not bundle a virtual machine, container runtime, Weston or Niri. Native Wayland software can run where the host supports it. See [Machines](@/docs/user/machines.md).

## Graphics

See [Graphics](@/docs/user/graphics.md) for current driver policy and device limits.

## Jailbreak channel

See [Which build do I need?](@/docs/user/which-build.md) for distribution channels and how to confirm available artifacts.
