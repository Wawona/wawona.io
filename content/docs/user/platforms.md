+++
aliases = ["docs/platforms"]
title = "Platforms"
description = "Where Wawona runs, and what each host can do."
weight = 3
date = 2026-12-07

+++

Wawona is a Wayland compositor that runs on many devices. The Machines and Settings screens use Exact on every host below.

## Matrix

| Host | Status | Notes |
|---|---|---|
| macOS | available | Each Linux app can get its own Mac window. |
| iOS / iPadOS | available | Store build. Multi-window on iPad. |
| visionOS | available | Spatial windows. |
| tvOS | available | Remote and focus-friendly UI. |
| watchOS | available | Shows the session on the watch face. |
| Android | available | Play store path. |
| Wear OS | planned | Watch host still in progress. |
| AsteroidOS | planned | Watch host still in progress. |
| Linux | available | Desktop build (AppImage). |
| Windows | planned | Host still in progress. |
| Web | planned | Browser host still in progress. |

## What Machines are for

A Machine is a saved link to a Linux guest or remote. Guests stay outside Wawona and attach over the bridge. Wawona does not ship its own VM, container, or package runtime inside the app.

## Graphics

On current Apple systems Wawona uses KosmicKrisp. Older Apple systems use MoltenVK. OpenGL goes through Vulkan. There is no graphics-driver picker in Settings.

## Jailbreak channel

Jailbroken iOS packages ship from [repo.wawona.io](https://repo.wawona.io/). TrollStore `.tipa` sideload builds are on [Download](/download/), next to the App Store path and the Mode A `.ipa`.
