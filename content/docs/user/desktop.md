+++
aliases = ["docs/desktop"]
title = "Desktop and LockScreen"
description = "macOS Classic Take Over is implemented. iOS: TrollStore IOMFB in-app and Sileo tweaks. Android Home still planned. Not Wawona Swinging Bridge."
weight = 10
date = 2026-08-25

+++


**macOS Classic Desktop Replacement exists** on `wawona-macos-desktop-host`. For one login session Wawona unloads Apple WindowServer (after IOWatchdog coverage) and presents a native compositor or kmscube on **iland userspace DRM/KMS/GBM**. That is a custom framebuffer: Linux-shaped KMS/GBM in process, mapped to a **fullscreen Metal** view. Wawona does not open `/dev/dri`. With WindowServer gone, this session does **not** composite Aqua (no Dock, menu bar, or Finder under the compositor). Logout returns Aqua. **LockScreen** (the greeter) and **Android** Default Home + LockScreen APIs are still in development.

How iland, Mode B `libwayland-mac.dylib`, and `iGetty` fit together: [iland](@/docs/contributor/iland.md).

This is **not** [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md) (the app bridge). Do not confuse the two.

## What this is

Make Wawona the **host desktop environment** and, later, the **lock screen**, with a Wawona **machine picker**. Machine profiles for these roles are **native ports only**.

## Platforms

| Platform | Gate | What exists today |
|----------|------|-------------------|
| macOS | planned (LockScreen unfinished) | Classic Take Over on `wawona-macos-desktop-host`. SIP fully disabled. KEEP_WS probe. Path C planned. |
| Android | planned | Default Home App + LockScreen APIs. **no root**, no fallback tier |
| iOS / iPadOS | website only | **TrollStore** `.tipa`: IOMobileFramebuffer own-display Desktop/LockScreen in-app. **Sileo** ([repo.wawona.io](https://repo.wawona.io)): same engines plus SpringBoard / ElleKit tweaks. Still in development. Same story on iPhone and iPad. |
| App Store iOS / iPadOS / tvOS / watchOS / visionOS | forbidden | Not offered in store builds |
| Linux | forbidden | Not supported |

## iOS / iPadOS channels (Desktop)

| Channel | Desktop + LockScreen | Swinging Bridge |
|---------|----------------------|-----------------|
| App Store / TestFlight | No | No |
| TrollStore (`.tipa` + `ldid`) | Yes (IOMobileFramebuffer in-app) | No |
| Sileo (`repo.wawona.io`) | Yes (IOMFB and/or SpringBoard + ElleKit) | Yes (separate product; Sileo only) |

App Store / TestFlight materials must not discuss jailbreak, TrollStore, or framebuffer SPI. See [Mode A and Mode B](@/docs/user/mode-a-b.md).

## macOS: Mode A vs Mode B

| Mode | Artifact | When |
|------|----------|------|
| A (default) | `libiland_userland.a` | Always legal. In-window compositor. SIP may stay on. |
| B | `libwayland-mac.dylib` in `wawona-macos-desktop-host` | SIP **fully disabled** (`csrutil disable` in Recovery) **and** Settings → Desktop **and** Replace now. `csrutil enable --without debug` is not enough. |

Default `.#wawona-macos` never ships the Mode B dylib. Mode A must keep working while you test Mode B. macOS is **never** App Store feature-gated. See [macOS](@/docs/user/macos.md).

### WindowServer options

| Option | WindowServer | Status |
|--------|--------------|--------|
| Classic | Unloaded; Mode B owns the panel | Implemented (kmscube proof; weston DRM / niri tty) |
| KEEP_WS | Left up; Aqua stays | Implemented (`Wawona --mode-b-probe`) |
| Path C | Parked; Cocoa still has WS for Swinging Bridge | Planned after multi-TTY |

## How to use Classic (friends path)

Needs the **desktop-host** build, SIP fully disabled, and administrator once for Path B on first Enable or install.

1. Settings → Desktop → **Enable Desktop Replacement**. That runs doctor, heal, Path B (`claim-install --path-b`), and syncs the helper + dylib for this build, then the native Restart sheet. It does **not** take over the screen.
2. Reboot. Confirm `/var/db/iowatchdog-tools/claim-ok` shows `path=b sticky=1` **and** live Disable (marker or Path B sock `done=1`). `claim-ok` alone can be stale.
3. Choose a Desktop machine: **weston** or **niri**. Demo clients (`kmscube`, `weston-terminal`, `foot`) are not eligible as the Desktop machine. F7 still overlays kmscube **inside** a Classic session.
4. Settings or the menubar → **Replace now**. Classic unloads WindowServer only after IOWatchdog Disable ACK.
5. Logout, or Ctrl+Option+Backspace (Fn+Ctrl+Option+Backspace on a MacBook), to return Aqua. Next login does not auto-engage.

CLI equivalents:

```bash
Wawona --mode-b-prepare    # same as Enable
Wawona --mode-b-ready
Wawona --mode-b-engage     # Replace now
Wawona --mode-b-probe      # KEEP_WS, WindowServer stays up
```

### After Take Over

`iGetty` owns VTs. Ctrl+Option+F1-F6 switches. F7-F9 overlay kmscube, gbm-es2-demo, vkcube-kms. Type `weston` or `niri` in a text VT. Wrappers detect Classic because **WindowServer is down**. They prefix `DYLD_INSERT_LIBRARIES` on that exec only (never export it in the login shell; Apple `/bin/*` is `arm64e`).

Session compositor uses iland userspace DRM:

- weston `--backend=drm`
- niri `NIRI_BACKEND=tty`

Inner weston/niri started **inside** that session stay nested Wayland clients. Do not `sudo niri` / `sudo weston`. Do not nest the **session** compositor on Wawona (there is no host Wayland after Classic).

While Aqua is up, honour Display Backend: `auto` is nested Wayland. Leaked `WWN_MODEB_TTY` in Aqua is a bug.

### Install and updates (helper + dylib)

Classic Take Over runs `/Library/Application Support/Wawona/run-modeb.sh` and the copied `libwayland-mac.dylib`, not the app bundle alone. Wawona keeps these in sync automatically:

- **`nix run .#install`** copies the app, LaunchAgents, **and** the Mode B helper + dylib + sudoers for this build (administrator once). No extra flags.
- **Opening Wawona** (desktop-host) syncs the helper when it is missing or points at an older build.
- **Settings → Desktop → Enable** also syncs before arming Path B.

After you change the helper, the Mode B dylib (`iLand`), or `igettyd` (`iGetty`), run `nix run .#install` or open the new build once. Install does **not** Take Over, unload WindowServer, or touch `watchdogd` beyond re-enabling a job that a prior session left disabled.

If the helper still points at a previous `/nix/store/…-wawona-macos` path, Classic Take Over uses the old `igettyd` and old dylib. Wawona fails closed in that case: sync the helper, do not Take Over with a mixed store.

Contributor compile notes: [Compilation](@/docs/contributor/compilation.md#install-and-updates-desktop-host).

### Safety (macOS 26)

Never Take Over / unload `watchdogd` without sticky Path B ACK and live Disable. Never attach a debugger to `watchdogd` or WindowServer. Never `kickstart -k` watchdogd. Never `export DYLD_INSERT_LIBRARIES` in the login shell. Stage must never run `iowatchdog-tools disable`.

## How it was implemented

| Piece | Repo | Role |
|-------|------|------|
| Mode A archive | [`iLand`](https://github.com/Wawona/iLand) | `libiland_userland.a`, in-window present |
| Mode B dylib | `iLand` `iland-baremetal` | `libwayland-mac.dylib`, Mach IPC → `framebufferd` |
| IOWatchdog Path B | [`iowatchdog-tools`](https://github.com/Wawona/iowatchdog-tools) | Sticky Disable ACK before unloading `watchdogd` |
| VTs / getty | [`iGetty`](https://github.com/Wawona/iGetty) | `igettyd`, Doorman session, F1-F9 |
| SIP + Settings + Take Over | [`Wawona`](https://github.com/Wawona/Wawona) | `WWNSipStatus`, `WWNDesktopReplacementController` |
| Session weston DRM | [`repo.wawona.io` deb catalog](https://repo.wawona.io/deb) | `--backend=drm` over iland. Weston ships as a deb. No separate fork repo. |
| Session niri DRM | [`repo.wawona.io` deb catalog](https://repo.wawona.io/deb) | `NIRI_BACKEND=tty` after Classic. Niri ships as a deb. No separate fork repo. |

Userspace only. Virtual `/dev/dri` terminates in iland. Never a kernel module.

## Still planned

- LockScreen greeter (Phase E)
- Path C parked WindowServer (needed for Swinging Bridge + Desktop together)
- Android Default Home + LockScreen APIs
- iOS/iPadOS TrollStore IOMFB greeter and Sileo SpringBoard tweaks (`repo.wawona.io`)

## Android

Default Home App + LockScreen APIs. **No root required.** No MediaProjection "fallback" for Desktop.

## iOS / iPadOS and repo.wawona.io

- **TrollStore**: `Wawona-{calver}-iOS-arm64.tipa` with `ldid`. Desktop/LockScreen via **IOMobileFramebuffer** inside the Mode B app. No ElleKit. No Swinging Bridge.
- **Sileo**: Mode B IPA / rootless and rootful `.deb` from **repo.wawona.io**, plus ElleKit SpringBoard tweaks. Full Mode B including Swinging Bridge and host APT.

Neither path is part of the App Store Wawona app. Flavors: [Which build do I need?](@/docs/user/which-build.md).

Canonical engineering notes: [iland-mode-a-b-desktop.md](https://github.com/Wawona/Wawona/blob/development/docs/iland-mode-a-b-desktop.md). Present sinks (including IOMFB): [linux-dmabuf](@/docs/contributor/linux-dmabuf.md).
