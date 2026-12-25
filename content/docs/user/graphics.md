+++
aliases = ["docs/graphics"]
title = "Graphics"
description = "How screens and graphics backends are chosen."
weight = 9
date = 2026-08-25

+++

Wayland clients supply their rendered images through shared memory or graphics buffers. Wawona's compositor presents those images through the host's graphics system.

## Drivers

The [current graphics engineering policy](https://github.com/Wawona/Wawona/blob/353ce5a0c8cf7f1fe40bcca2b94479058efd78d1/docs/agent-rules/wawona-host-wayland.md) specifies:

| Host | Graphics target |
|---|---|
| Apple operating systems, version 26 or newer | KosmicKrisp (Vulkan on Metal) |
| Older Apple operating systems | MoltenVK (Vulkan on Metal) |
| Android, Linux and Windows | System Vulkan |

OpenGL is intended to run through Zink, which translates OpenGL commands to Vulkan. The product policy does not offer a graphics-driver picker. These are architecture choices, not proof that every device can run every graphics application programming interface (API).

## Platform ceilings

Some devices have limited graphics interfaces, memory or display capabilities. A host may support central processing unit (CPU) shared-memory rendering before graphics processing unit (GPU) buffer import or accelerated OpenGL/Vulkan is verified.

Check [platform evidence](/compatibility/) and [protocol evidence](/compatibility/protocols/) for each host. Contributors can consult the [Linux direct memory access buffer (DMA-BUF) reference](@/docs/contributor/linux-dmabuf.md) for technical context.
