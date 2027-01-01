+++
title = "Wawona turns one! Happy New Year!"
description = "Alex Spaulding reflects on Wawona’s first year: a cross-platform Wayland compositor, EWU research, Rust, native Exact UI, and what’s next in 2027."
date = 2026-12-31
authors = ["Alex Spaulding"]
[extra]
author = "Alex Spaulding"
author_url = "https://www.aspauldingcode.com/"
seo_title = "Wawona turns one: A year of Wayland compositor development"
cover_image = "images/logo/wawona.png"
cover_webp = "images/logo/Wawona-light-512.webp"
cover_alt = "Wawona Compositor app icon depicting a silver suspension bridge over blue water"
cover_width = 1024
cover_height = 1024
cover_mime = "image/png"
cover_bytes = 613816
+++

Happy birthday, Wawona Project! 🎉

November 15, 2025. That's the date Wawona's original repository was created, and the first surviving commit was made at 9:50 p.m. Pacific.

It's now New Year's Eve, 2026, rolling into 2027.

Yes, I know. I'm a little late. Happy belated first birthday, Wawona!

I'm Alex Spaulding, the computer science student who started this thing! I've been looking through the Git history for this post, and I forgot how much stuff I had experimented with over the last year.

## How it started: CALayerWayland (November 2025)

I was learning about desktop environments, Wayland compositors, and macOS tweaks. I had the simple thought: why isn't there a WSLg for macOS yet? We have containers. We just need the graphical user interface (GUI)...

I wanted to see whether I could render Wayland surfaces using Core Animation layers on macOS. The idea was to take surfaces from the Wayland protocol and composite them in the right order, from back to front, inside a native Mac window. That's where CALayerWayland came in.

For context, [Wayland](https://wayland.freedesktop.org/) is a protocol that lets applications communicate with a compositor. A compositor receives the application's buffers, puts them on screen, and routes things like keyboard and mouse input back to the application. I wanted the compositor side of this to work on a Mac.

I dug up the [earliest surviving `README` and commit](https://github.com/Wawona/Wawona/tree/2329964dc0b8bbee4ffd73ed763ce8ca80fee05d). Check this out!

{{ screenshot(id="anniversary-calayer-weston") }}

{{ screenshot(id="anniversary-calayer-waypipe") }}

That's Weston running in a Mac window, and a Wayland terminal showing NixOS on my Linux machine. Look at that very blue terminal! I was extremely excited just to see those pixels appear on my Mac.

Back then, the project was largely C and Objective-C, with libwayland-server, Cocoa, Core Animation, and Metal. There was no nicely organized Machines view, no fancy sidebar, no universal frontend. Just a compositor, a lot of debug output, and a bunch of experiments.

It took about two weeks before I began experimenting with [iOS safe-area handling](https://github.com/Wawona/Wawona/commit/b40dae49) and then [an Android compositor](https://github.com/Wawona/Wawona/commit/98e6bc17decb78dd5902c9e66444d2e913cbe325) on November 30. The actual commit message was “We did a buncha shii. Add Android compositor”.

## A lot more than a Mac compositor (early 2026)

By February, [Wawona v0.2.2](https://github.com/Wawona/Wawona/releases/tag/v0.2.2) marked the migration to a Rust compositor core, alongside initial iOS and Android work. I was tackling buffer scaling, multi-touch, window transitions, output management, and the fun problem of figuring out why a window had incorrect shadows or disappeared.

{{ screenshot(id="archive-a68fcfd22875f5a297f358dbd4f15b2c401f9719c200d13acc1f9bb3c2e2e74c", max_width="420px") }}

This is one of the earliest Android screenshots I could recover. By this point, I wasn't really satisfied with supporting only one operating system.

I also got DOOM running in a window on macOS, over Waypipe! Here's the screenshot from back then. You can even see the presentation timing warnings from Waypipe in the terminal behind it.

{{ screenshot(id="anniversary-macos-doom-waypipe") }}

I started exploring how the same compositor could work on iPadOS, Android, Linux, and eventually the rest of the Apple family. There were experiments with nested desktop environments like Weston, KDE Plasma and Xfce, and [nested niri](https://github.com/Wawona/Wawona/commit/49630a34). The [Wawona gallery](https://wawona.io/gallery/) has a bunch of those older screenshots, if you're curious.

A huge part of this was figuring out how to port the software that makes up a Linux desktop in the first place. I started separate projects for graphics compatibility, input libraries, cross-compilation, bundled clients, and shell experiments. I even made [wwn-mcp](https://github.com/Wawona/wwn-mcp) to help agents understand and test the compositor.

I eventually created [Wawona Ports](https://github.com/Wawona/Ports), which focuses on native Darwin ports of Wayland, X11, graphics libraries and toolkits. I don't want every project to reinvent the exact same patch for every dependency. Fix the lower-level portability issues once, and let other applications and toolkits benefit. That's something I hope we can contribute back to the open-source ecosystem.

## Presenting Wawona at my university (April 2026)

On April 14, I got to present Wawona at my university! I participated in the Eastern Washington University (EWU) Student Research and Creative Works Symposium, with Karen Thurston as my faculty mentor. My poster was called **Native Wayland Compositing on Apple Ecosystems: Assessing the Feasibility of “Wawona” Compositor**.

I brought a demo setup and a printed poster to show what I'd gotten working and what I was still researching. I showcased the Rust core, native graphics backends, Linux apps on Apple and Android devices, and the Nix build pipeline. The poster features [Weston](https://wayland.pages.freedesktop.org/weston/) and [Sway](https://swaywm.org/) as nested Wayland compositors. It also highlights [Mesa's KosmicKrisp](https://docs.mesa3d.org/drivers/kosmickrisp.html), the Vulkan driver built on top of Apple's Metal application programming interface (API).

My submitted abstract recorded 68 advertised Wayland protocol globals, with roughly 10 fully functional protocols and 8 partially implemented at the time. This was a snapshot of the research, not a claim that all 68 already worked!

Here are the photos from that day. I'm pretty happy to have these preserved.

{{ screenshot(id="ewu-symposium-discussion-1") }}

{{ screenshot(id="ewu-symposium-discussion-2") }}

{{ screenshot(id="ewu-symposium-portrait-1") }}

And here's the entire research poster:

{{ screenshot(id="ewu-symposium-poster") }}

My research poster is now archived in EWU's digital library, too! Here's my [original abstract and symposium session](https://dc.ewu.edu/srcw_2026/ps_2026/p2_2026/31/), and here's the [actual research poster in EWU Digital Commons](https://dc.ewu.edu/srcw_2026/works_2026/works_2026/15/) if you want to download it in full resolution. It's pretty neat that years from now, I can go back and see what Wawona looked like in April of 2026.

## The research: Graphics

Oh boy. Graphics.

Metal, KosmicKrisp, Adreno, Freedreno, Mesa, Turnip, ANGLE, MoltenVK, Vulkan vs. OpenGL... Wawona has been struggling to find the right way forward here for a long time.

Wayland clients and Linux like to speak different graphics APIs. And, they *love* talking to the kernel.

Wawona is a *rootless* Wayland compositor. We can't just have a Linux application talking directly to a Mac's graphics processing unit (GPU). Linux's Direct Rendering Manager (DRM) and DMA-BUF interfaces aren't native to macOS. On the modern Apple GPU side, we're dealing with Metal. And, Metal is not Vulkan or OpenGL! So, how the heck do we get the buffers from the Wayland client onto the screen of a device that doesn't even run Linux?

That's part of why I've been experimenting with [iLand](https://github.com/Wawona/iLand). I've been trying to provide some of the graphics interfaces that Linux software expects, like [EGL](https://www.khronos.org/egl/) and generic buffer management (GBM). For that, I've been experimenting with IOSurface and Metal on Apple devices. There's quite a bit to account for when you don't have a Linux kernel on the compositor side.

I got to play around with [OpenGL and Vulkan Wayland cube demos](https://github.com/Wawona/Wawona/commit/03b146ee) and [Wayland EGL](https://github.com/Wawona/Wawona/commit/e6454f18). Seeing a spinning cube on your Mac is one thing. Seeing it rendered by a Wayland client, through Wawona, with the buffers and synchronization handled properly... now *that* is pretty cool!

And, it's not just graphics. Wayland and a lot of Linux libraries make assumptions about the Linux kernel. We need things like epoll-shim for some of these Linux-specific event and timer interfaces, too.

There's still a headache here: software rendering, GPU acceleration, and forwarding GPU buffers between operating systems all have different requirements. I want Wawona to support as much as the hardware and operating system (OS) allow.

## The experiments that went way beyond Wayland

I didn't just want to forward applications at the time. For a while, I wanted Wawona to manage everything: Linux virtual machines, containers, even WebAssembly packages. I wanted to see how much I could run locally on these devices.

In July, I explored [Apple's Virtualization.framework for NixOS guests](https://github.com/Wawona/Wawona/commit/4327fa06), microvm.nix and vfkit. I worked on container image browsing, importing root filesystems and connecting graphical sessions to the host compositor. I even experimented with running Linux guests on iPhones without just-in-time (JIT) compilation.

Then came [Wawona Relay](https://github.com/Wawona/Relay). Relay explored several ways of running software locally: Linux virtual machines (VMs), Open Container Initiative (OCI) containers inside VMs, and a WebAssembly runtime. I worked on a WebAssembly System Interface (WASI) package manager, wpm, so a small application could potentially be distributed as a portable WebAssembly module. I tried running things like coreutils, fastfetch, zsh, graphical demos, and nested compositors across the Apple family and Android.

Here's an actual photo of my Apple Watch running an experimental in-process terminal and fastfetch:

{{ screenshot(id="anniversary-watch-terminal", max_width="420px") }}

A terminal on my watch! I wouldn't actually want to use a terminal on this tiny of a screen, but I wanted to see if I could get it to work.

And there was [a bundled WASI GUI demo on watchOS](https://github.com/Wawona/Wawona/commit/9e0286e4) too. I've explored Linux forwarding on my Oppo Watch XL (Beluga), and AsteroidOS is an especially interesting Linux-based watch operating system. These little devices really are computers!

I also explored direct-display and desktop replacement on Apple devices. [iGetty](https://github.com/Wawona/iGetty), [iomfb-rs](https://github.com/Wawona/iomfb-rs), [framebuffer-replace](https://github.com/Wawona/framebuffer-replace), and the [virtual iOS research lab](https://github.com/Wawona/wwn-vphone) are some of the remnants of that work. The idea of a Wayland-based desktop on an Apple device is still something I'd like to investigate, but these are privileged research projects, not ordinary store features.

I was now trying to maintain a compositor, a hypervisor-backed VM frontend, container management, and a WASM runtime. That was a bit much for one student.

## A change in direction: Wawona Bridge

So, I've narrowed down what Wawona itself is going to do: **present application windows.** The VM, container, or machine that runs those applications is external to Wawona.

Containers and VMs aren't going away from people's workflows. You can have a Linux machine, a VM in UTM, a container through Apple Container or Colima, or a remote machine somewhere else. I want you to be able to connect to it, use its graphical applications and have those windows feel like part of your own operating system.

On iOS, a general-purpose local guest engine has to contend with platform restrictions, including access to JIT and hardware virtualization, as well as [App Store review rules](https://developer.apple.com/app-store/review/guidelines/). Interpreting instructions on the central processing unit (CPU) can work for experiments, but it wasn't getting me to the experience I actually wanted to ship. There are exceptions and different distribution routes, but I don't want the ordinary Wawona app to depend on them.

So, I'm retiring Relay from the product direction. The experiments are still there, and I'm glad I did them. I'm not going to make Wawona itself a VM, container or WASM runtime anymore.

I started with Secure Shell (SSH) and Waypipe written in C, then experimented with [Waypipe in Rust](https://github.com/Wawona/wwn-waypipe). Now I'm working on Wawona Bridge, a connection and presentation approach for Wawona itself. I want connecting to a machine to be simple. Users shouldn't need to configure Linux-specific environment variables, resolve dependency headaches, or manually expose ports. I'd like secure SSH and private-network connections, including services like Tailscale, to feel natural. This is still being developed.

There's also a separate experiment called [Wawona Swinging Bridge](https://github.com/Wawona/Wawona-Swinging-Bridge), formerly anowaW. The idea is the reverse direction: make a host application's window available as a Wayland surface to a Linux compositor. That's not the same thing as Wawona Bridge, and it isn't ready yet.

## The GUI: what an absolute headache!

Wawona started with a command-line interface on macOS. It was only natural to expand that into an AppKit interface: a control panel to configure machines and open sessions. I used artificial intelligence (AI) to experiment with an AppKit grid because I wasn't about to learn all of AppKit first, lol.

I loved the way the AppKit interface looked. But, after considering iOS support over SSH + Waypipe, I needed both AppKit and UIKit. Then I wanted Android support, too.

Using Rust with a foreign function interface (FFI) to call platform-native user interface (UI) frameworks was getting to me. My frontends were fragmented. I tried UniFFI, SwiftUI, Jetpack Compose, and even Skip. I can't tell you how bad the UI regressions got when an agent tried to fix the interface on a different device.

By summer 2026, I had been experimenting with SwiftUI on the Apple side and Compose on Android. Apple's Liquid Glass and Google's Material Design 3 Expressive also made me realize something: I really care about having a premium, platform-native interface. I didn't want to slap a Mac UI on an Android device. I wanted that oh-so-premium Material Design 3 Expressive on Android, and actual AppKit/UIKit on Apple's devices.

### Enter Exact UI

What a wild time to be alive!

[Expo's Exact](https://github.com/expo/exact) is a Rust-based UI framework with a shared, declarative interface description. Its goal is to let an app share UI structure while retaining the platform's own controls where appropriate. That's exactly the direction I wanted to pursue.

I started experimenting with Exact 2, and I'm now working with [a Wawona fork of Exact 3.x](https://github.com/Wawona/exact). The aim is to have one shared Wawona interface contract and Rust application logic, with a Rust-driven renderer and native presentation on each target.

AppKit on macOS. UIKit on iPhone and iPad. Native Windows controls on Windows. GTK and libadwaita on Linux. HyperText Markup Language (HTML) and Cascading Style Sheets (CSS) on the web. Material Design on Android. And for devices Exact doesn't cover yet, we're working to fill those gaps rather than giving up on them.

For example, I've been working on Exact UI support for [AsteroidOS](https://asteroidos.org/), an open-source Linux-based smartwatch OS. Here's an experimental native Qt lab where I compared the stock Calculator app with the same calculation using our Exact UI fork. Stock is on the left, Exact UI on the right. Both actually arrive at 5 when you enter 2 + 3.

{{ screenshot(id="wawona-exactui-asteroidos-calculator-qt-comparison", max_width="520px") }}

It's not 1:1 yet. Compare the two; there are differences in spacing and typography. But, that's Exact UI using native Qt controls! These screenshots are from a desktop Qt lab at watch resolution, not from a physical AsteroidOS watch. [See the actual experiment in our Exact UI fork](https://github.com/Wawona/exact/tree/7eb23e9e0249bc85e5ea7997f53cab964e19b301/host/asteroid/qt/pairs/native).

Here are some of the actual development builds from the very end of 2026. None of these screenshots are a promise that the entire platform is supported today.

{{ screenshot(id="anniversary-exact-macos") }}

{{ screenshot(id="anniversary-exact-ios-portrait", max_width="420px") }}

{{ screenshot(id="anniversary-exact-ios-landscape") }}

{{ screenshot(id="anniversary-exact-linux") }}

I want to have 1:1 functionality everywhere: machine profiles, tags, search, filters, connection settings, and session controls. The UI should still follow the design guidelines of the platform. A watch doesn't make sense with a desktop sidebar. Mobile Linux isn't a desktop shrunk down to a tiny screen. Older iOS shouldn't look like a fake version of iOS 27.

And I'm going to be super picky about the UI. Even the fonts, the icons, the density of the rows, the scroll behavior and navigation animations matter to me. I want the app to feel instant.

## A couple of cool Wayland features

Some cool Wayland features I've been working on:

### High dots per inch (HiDPI)

When a Mac has a Retina display, its logical coordinate system and the physical pixel grid aren't the same thing. At a typical 2x scale, drawing a 400-point-wide window requires 800 physical pixels horizontally. The compositor and client need to agree about scale, including when the window moves between displays.

I've worked on buffer scaling, output information, and [fractional-scale notifications](https://github.com/Wawona/Wawona/commit/a338b62a). That's important for getting crisp text and graphical applications on high-DPI displays rather than blurry, stretched pixels. There's still work to do for scale changes and different GPU paths across platforms.

### The system bell

This one's kinda fun. You're using a terminal emulator, and it wants to ring the system bell. Instead of having to play an audio file inside the Linux application, it can ask the compositor to do so through the [xdg-system-bell](https://wayland.app/protocols/xdg-system-bell-v1) protocol, if available.

On macOS, that's meant to ring the actual Mac system bell! Try pressing Backspace in System Settings when no text field is focused. The [October protocol work](https://github.com/Wawona/Wawona/commit/a338b62a) includes the bell, fractional scale and popup focus handling.

### Client-side vs. server-side window decorations

Client-side decorations (CSD) are the window's titlebar and controls drawn by the application itself. Server-side decorations (SSD) are drawn by the compositor or host window system.

On macOS, I want the latter to give you proper traffic lights, native title and toolbar chrome, resizing and window shadows. The [xdg-decoration protocol](https://wayland.app/protocols/xdg-decoration-unstable-v1) lets the client and compositor negotiate who's responsible for decoration. Wawona has [worked on that negotiation](https://github.com/Wawona/Wawona/commit/295a5a75).

Where supported, I want a user to be able to choose the default negotiation behavior, prefer the application's own decorations, or request native host decorations. That last one isn't a magic fix for every app: the client has to support the protocol and the negotiated configuration.

### Input, windows and the little things

Think clipboard, keyboard layouts, mouse and touch, scroll, input methods, popups and drag and drop. I also want to open applications in native tabs or windows, and resize from any edge or corner.

Imagine you're copying text from a Linux application and pasting it into a Mac app, or dragging something between windows. You shouldn't have to think about the fact that one of those apps is a Wayland client. I've been working on these paths, including [drag-and-drop](https://github.com/Wawona/Wawona/commit/e704586e) and [Wayland conformance fixes](https://github.com/Wawona/Wawona/commit/0f797ff6). Some are demonstrated on specific hosts; others still have open tests and platform-specific limitations.

The long-term goal is to support all applicable Wayland protocols, including compositor extensions where it makes practical sense. A watch doesn't have every input device a desktop has, and a web browser can't expose every operating-system capability. Instead of pretending the limitations don't exist, I want Wawona to make them explicit.

## Wawona's North Star: 2027 and beyond

Wawona aims to support *all* of these platforms. Even the less popular ones! I want to support old hardware too, including iPhones and iPads that haven't gotten an OS update in years.

Here are some of the targets I'm aiming for:

- **Apple:** Mac, iPhone, iPad, Apple Watch, Apple TV and Vision Pro. Older OS versions matter too.
- **Google and Android:** Android phones and tablets, foldables, Wear OS and Android XR for extended reality.
- **Microsoft:** native Windows support.
- **Web:** a browser-native application, with progressive web app (PWA) support where appropriate.
- **Free and open platforms:** desktop and mobile Linux, AsteroidOS, Berkeley Software Distribution (BSD) systems and Darwin beyond macOS. Eventually, I'd love to investigate Haiku, the BeOS-inspired operating system.

These are development targets, not a list of completed ports. I'm currently prioritizing getting the native interfaces up to the same quality bar before expanding our Wayland support.

For older Apple devices, the immediate legacy engineering goal is iOS 13 through current iOS. After that, I want to see how far we can push backward, all the way to iOS 6 on both iPhone and iPad. That's before iPadOS even existed! I have started setting up historical Xcode and simulator environments to do real comparisons with the original UIKit design guidelines and graphics APIs. We can't assume that Metal exists on every iOS device.

### Mode A and Mode B

I've separated Wawona's intended distribution paths:

- **Mode A:** ordinary, non-privileged apps intended for App Store / Play Store compliance, without relying on jailbreaking, disabling System Integrity Protection (SIP) or private privileged access. For iOS, our current development policy targets iOS 17 and newer.
- **Mode B:** separate experimental or privileged builds for supported sideloading and jailbreak environments, including the planned legacy iOS work and desktop-replacement research. Package distribution is planned through [repo.wawona.io](https://repo.wawona.io/) where appropriate.

Neither label means an app has been approved by a store or that every feature is ready. It's a distinction that lets us set realistic boundaries without sacrificing the broader research goals.

I'm documenting the actual progress instead of trying to guess a completion percentage. Check out the [Wawona compatibility atlas](https://wawona.io/compatibility/) and the [Wayland protocol matrix](https://wawona.io/compatibility/protocols/). The North Star is my list of goals: native UI everywhere, device coverage, working application presentation and protocol support. We'll use repeatable continuous integration (CI) and continuous delivery (CD) tests to demonstrate what actually works.

## Build fast, break things... and learn

One thing I wanted to try with this project was a fast, experimental approach to development. I'm inspired by the way Elon Musk talks about moving quickly, testing ideas, learning from failures and iterating. Build fast, break things. Then figure out why they broke!

A lot of Wawona is LLM-driven development. I've been using AI agents to learn about the stack, build and test experiments, explore documentation and work on code across platforms. This is also part of my academic learning. I'm a computer science student at Eastern Washington University, where I'm doing directed study around building a universal Wayland compositor.

But, I don't have all the money in the world!

I'm a college student, temporarily without personal earnings, and I've personally fronted over $10,000 on this project during 2026 alone. A huge amount of that has been the cost of agentic development, alongside testing and tooling. I'm proud of how much I've learned, but I can't sustainably fund everything on my own forever.

Our work has been getting pretty fragmented on GitHub, and I want to consolidate it without losing any of the progress! In 2027, I'm prioritizing the Exact UI fork, native presentation on each device, tests for each platform in CI/CD, and getting more of our compositor functionality working.

## Want to help?

Wawona is MIT-licensed, open-source, and a student-led community project. I want it to stay that way. The project isn't a registered organization yet, and I'm not building a business out of it.

If you're interested in Wayland, graphics, Rust, Linux, platform-native UI, remote application presentation, accessibility, or even experimenting with AI-assisted engineering, I'd love to hear from you. I'd like to build a small, committed core contributor team in 2027. There are plenty of things to work on, including the [Exact UI fork](https://github.com/Wawona/exact), [Wawona Ports](https://github.com/Wawona/Ports), platform testing, docs, and Wawona itself.

Testing an older device, filing a useful issue, reviewing a patch, or helping us understand a protocol is a contribution too. You don't have to spend money to help.

If you're able to help financially, partnerships, sponsorships, and donations would go a long way towards helping me continue this project without going into debt. Support would help with developer time, AI tooling, test hardware, CI infrastructure and making the project more sustainable.

- [Contribute to Wawona on GitHub](https://github.com/Wawona/Wawona)
- [Report an issue or suggest an improvement](https://github.com/Wawona/Wawona/issues)
- [Support Wawona](https://wawona.io/donate/)

Thank you to everybody who has followed the project, asked questions, tested something, given feedback, or shared the idea with somebody else. And thank you to the Wayland, Rust, Mesa, Smithay, Expo and open-source communities for building the software that makes all of these experiments possible.

I started this project because I wanted Wayland apps to feel native on macOS. Now I want them to feel native on just about everything!

Happy belated birthday, Wawona, and **Happy New Year!!!** 🎉

Alex
