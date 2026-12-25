+++
aliases = ["docs/desktop"]
title = "Desktop and LockScreen"
description = "Experimental desktop and lock-screen research, separate from ordinary Wawona."
weight = 10
date = 2026-08-25

+++

Wawona's normal role is to bring Wayland applications into the host's own windows or scenes. Replacing the host desktop or lock screen is separate research, not a requirement for using Wawona.

## What this is

Desktop replacement would give Wawona control of an entire desktop session rather than presenting individual client windows. This can require privileges that normal applications do not have.

## Platforms

<a id="ios-ipados-channels-desktop"></a>
<a id="macos-mode-a-vs-mode-b"></a>
<a id="windowserver-options"></a>

Desktop and lock-screen replacement have been explored on macOS, iOS, iPadOS and Android. These are experimental paths, not verified product features. See the [platform evidence atlas](/compatibility/) for current capabilities and [Mode A and Mode B](@/docs/user/mode-a-b.md) for distribution policy.

## Experimental macOS research

<a id="how-to-use-classic-friends-path"></a>
<a id="after-take-over"></a>
<a id="install-and-updates-helper-dylib"></a>
<a id="safety-macos-26"></a>

Earlier development explored Classic Take Over, a mode that removes WindowServer and presents a fullscreen Metal session. The work involved the experimental desktop-host build, a watchdog helper and the iGetty session manager. The KEEP_WS experiment instead left WindowServer running; a parked WindowServer approach was planned.

These historical experiments are **not current installation instructions**. Do not disable System Integrity Protection (SIP), alter the watchdog or unload WindowServer to use ordinary Wawona.

## How it was implemented

Historical engineering context remains in [Wawona](https://github.com/Wawona/Wawona), [iowatchdog-tools](https://github.com/Wawona/iowatchdog-tools) and [iGetty](https://github.com/Wawona/iGetty). The earlier implementation notes are [preserved in the site history](https://github.com/Wawona/wawona.io/blob/4edabfaa0bc0cd178ef43cf9091679fd64a2e272/content/docs/user/desktop.md). They describe research at that revision, including old packaging assumptions, not supported instructions.

## Still planned

<a id="android"></a>
<a id="ios-ipados-and-repo-wawona-io"></a>

Host desktop and lock-screen integration require separate platform-specific verification. No shipping date is established here. [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md) is a different proposed feature for transferring host applications.

For ordinary use, start with [Machines](@/docs/user/machines.md).
