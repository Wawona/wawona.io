+++
aliases = ["docs/settings"]
title = "Settings"
description = "App-wide settings and per-machine overrides."
weight = 4
date = 2026-08-13

+++

Wawona Settings contains app-wide preferences. A machine can override applicable preferences for its own session.

## Where to find Settings

Look for Settings in Wawona's toolbar or Machines interface. The exact controls and their availability depend on the app version and host. The [platform evidence atlas](/compatibility/) records which interfaces have been verified.

## Display and windowing

Display preferences depend on the device's window management and display capabilities. Client-side decorations (CSD), drawn by the client, and server-side decorations (SSD), provided by the compositor or host, must be negotiated according to host capabilities.

## Graphics

The graphics driver is selected by host policy rather than a driver picker. See [Graphics](@/docs/user/graphics.md).

## Machines

Use [Machines](@/docs/user/machines.md) to create and edit connections to external or native-supported software. Available controls vary by host.

## Input

Input settings depend on the host's keyboard, pointer, touch and accessibility features. See [Keyboard and IME (input method editor)](@/docs/user/keyboard.md).

## Dependencies

A dependency list, where available, describes the software included in the current build, not every platform.

<a id="icloud-sync"></a>
<a id="local-shell"></a>

Earlier settings for bundled shell storage and shell resets are not part of the current host-first product. See the [retired local shell note](@/docs/user/shell.md).

## Desktop and Wawona Swinging Bridge

These are separate research projects, not ordinary settings requirements. See [Desktop research](@/docs/user/desktop.md) and [Wawona Swinging Bridge](@/docs/user/swinging-bridge.md).

## About and diagnostics

Where available, About shows version and diagnostic information. Review logs for private details before sharing. If the app cannot generate a report, use the manual alternative in [Reporting bugs](@/docs/user/reporting-bugs.md).

Contributors can consult the [development settings reference](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/docs/settings.md), noting that ongoing Exact UI changes may differ from that snapshot.
