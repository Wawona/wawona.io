+++
aliases = ["docs/macos"]
title = "macOS"
description = "Using Wawona on Mac."
weight = 6
date = 2026-08-25

+++

Wawona's macOS goal is to present individual Wayland clients in native AppKit windows, alongside ordinary Mac applications. WindowServer and the normal macOS desktop remain running.

## Two artifacts

The normal macOS product and the older experimental desktop-host work have different purposes. Check [Download](/download/) for published artifacts and [platform evidence](/compatibility/) for current verified capabilities.

## Present path

The compositor uses a shared Rust core and platform presentation. Native Mac window controls, focus, resizing and decoration negotiation require their own verification. See [Graphics](@/docs/user/graphics.md).

## Desktop Replacement (Classic)

Desktop replacement is separate research that may require elevated privileges. It is not necessary for normal Wawona use. Keep System Integrity Protection (SIP) enabled; see [Desktop and LockScreen](@/docs/user/desktop.md) for historical context.

## Wawona Swinging Bridge (planned)

Transfer of native Mac applications to another host is a separate proposed feature. See [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md).

## Guests

Use Wawona Bridge to connect software running in an external guest or remote machine. Secure Shell (SSH) is a typical transport. Apple Container, UTM and Colima are examples of external environments, not runtimes bundled by Wawona. See [Machines](@/docs/user/machines.md).
