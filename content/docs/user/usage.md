+++
aliases = ["docs/usage"]
title = "Usage"
description = "Everyday tips once a Machine is running."
weight = 3
date = 2026-08-13

+++

Use [Machines](@/docs/user/machines.md) to start a session.

## Touch

Linux windows need direct touch.

- iPhone / iPad / Vision: Settings → Touch Input Type = Multi-Touch.
- Android: turn Touchpad Mode off.

A mouse-style tap often does nothing inside the Linux window.

Typing uses your device keyboard. See [Keyboard and IME](@/docs/user/keyboard.md).

## Nested desktops

If the guest runs Weston or Niri, pick Display Backend in Settings when you need nested Wayland or DRM.

Extra software for jailbroken iOS: [Packages](@/docs/user/packages.md).

## Linux host

```bash
cargo xtask package appimage
```

Or install the AppImage from [Download](/download/).

## Report a bug

[Report a bug](@/docs/user/reporting-bugs.md).
