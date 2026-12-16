+++
aliases = ["docs/machines", "docs/vms", "docs/vms-containers", "docs/user/vms-containers"]
title = "Machines"
description = "Saved links to Linux guests and remotes."
weight = 2
date = 2026-12-07

+++

A **Machine** is a saved profile. It tells Wawona how to reach a Linux guest and what to show.

## What a Machine is

- A connection to a guest you already have: Apple Container, UTM, Colima, or SSH.
- The bridge that carries Wayland into Wawona.
- A row in the Machines list, with Start, Stop, and Focus.

## What a Machine is not

- A virtual machine engine inside Wawona
- A container engine inside Wawona
- A place to install in-app Linux packages

Linux apps and nested desktops run on the guest. Wawona shows their windows.

## Start / Stop / Focus

- **Start** opens the bridge and waits for apps.
- **Stop** ends the session. The profile stays saved.
- **Focus** brings the session back on screen after Start.

Closing a window on your device does not delete the Machine profile.
