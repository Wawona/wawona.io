+++
aliases = ["docs/getting-started"]
title = "Getting Started"
description = "Install Wawona and start your first Machine."
weight = 1
date = 2026-12-07

+++

Wawona shows Linux apps on your device. You pick a Machine, start it, and the app appears in a normal window.

## Get a build

1. Open [Download](/download/).
2. Pick your device. On iPhone and iPad you can use the App Store path when it ships, or sideload `.ipa` / TrollStore `.tipa`.
3. Jailbroken iOS packages live on [repo.wawona.io](https://repo.wawona.io/).

Unsure which file: [Which build do I need?](@/docs/user/which-build.md).

## First run

1. Open Wawona.
2. Create or pick a **Machine** (a saved link to a Linux guest or remote).
3. Press **Start**, then **Focus** if you need the session on screen again.

Your Linux guest stays outside Wawona (Apple Container, UTM, Colima, or SSH). Wawona bridges it in.

On phones and tablets, set touch to Multi-Touch before tapping inside a Linux window. See [Usage](@/docs/user/usage.md).

## Jailbreak packages

Add [repo.wawona.io](https://repo.wawona.io/) in your jailbreak package manager when you want Mode B packages. Store builds never look there.

## Building from source

See [Compilation](@/docs/contributor/compilation.md) if you change Wawona itself.
