+++
aliases = ["docs/nested-compositors"]
title = "Nested compositors"
description = "Weston and Niri stay real ports. Install as optional packages, not mandatory App Store archives."
weight = 22
date = 2026-12-07

+++

Weston and Niri remain **real** Wayland compositor ports. Fake entry points do not count.

They are **optional software**. Install later from [repo.wawona.io](https://repo.wawona.io/) for jailbroken iOS (and related hosts). The store app keeps the Wawona compositor and presents guest windows over the bridge.

Port fidelity still applies: same protocols and windowing path as upstream on Linux. Substitute the platform underneath (libc, EGL to ANGLE, host present for DRM-shaped clients). Display backend remains a user setting (`auto` / `wayland` / `drm`).
