+++
aliases = ["docs/packages", "docs/wpm", "docs/sileo"]
title = "Packages"
description = "Install Mode B Wawona, tweaks, and native Wayland clients from repo.wawona.io via Sileo on jailbroken iOS. Not App Store. Not Termux. Not wasm on this host."
weight = 13
date = 2026-09-07

+++

[repo.wawona.io](https://repo.wawona.io/) is the **Sileo / jailbreak** APT host. It publishes **Mode B Wawona** (Sileo `.deb` / TrollStore `.tipa`), Wawona tweaks, and native Wayland clients that run with Wawona on jailbroken iOS. It does **not** host wasm packages. It does **not** support Termux.

Browse: [repo.wawona.io/search](https://repo.wawona.io/search/).

| What | Where | Install with | Who |
|------|-------|--------------|-----|
| **Sileo packages** | [`/search/`](https://repo.wawona.io/search/) | Sileo (or another jailbreak APT client), or `apt` in NewTerm | **Jailbroken iOS / iPadOS**. Rootless and rootful. **Not** App Store. **Not** Termux. |

APT source: [`https://repo.wawona.io/`](https://repo.wawona.io/) (`Packages`). Architectures: `iphoneos-arm64` (rootless), `iphoneos-arm` (rootful), optional `iphoneos-arm64e` (RootHide).

## Search on the website

1. Open [repo.wawona.io/search](https://repo.wawona.io/search/).
2. Type a name. Expand a card for install commands, digest, and maintainers.
3. Install from Sileo, or copy `apt install <name>` for NewTerm.

Bookmarks [`/jailbreak/`](https://repo.wawona.io/jailbreak/) and [`/deb/`](https://repo.wawona.io/deb/) redirect into `/search/`. [`/termux/`](https://repo.wawona.io/termux/) and [`/wasm/`](https://repo.wawona.io/wasm/) are retired on this host and redirect the same way.

## Sileo (jailbroken iOS)

1. Open [repo.wawona.io](https://repo.wawona.io/).
2. Tap **Add to Sileo** (or another jailbreak APT client), or add the source by hand:

```text
https://repo.wawona.io/
```

3. Refresh sources. Search in Sileo, or browse [`/search/`](https://repo.wawona.io/search/).
4. Install. Cards copy `apt install <name>` for NewTerm.

```text
sudo apt edit-sources
# add: deb [trusted=yes] https://repo.wawona.io/ ./

sudo apt update
sudo apt install com.aspauldingcode.hello
```

One-shot CLI: `curl -sL https://repo.wawona.io/setup.sh | bash` (jailbroken iOS only).

Mode B IPA extras (Desktop, LockScreen, Swinging Bridge) are **Sileo Mode B** only. See [Mode A and Mode B](@/docs/user/mode-a-b.md).

## Do not

- Expect wasm / `wpm` packages on repo.wawona.io.
- Follow Termux / Android sideload instructions for this host (retired).
- Put Sileo APT URLs inside the App Store / Play app.
- Call this tree an App Store install path.

Store / Play extra software stays separate from this APT host. This page is how you **find and install** jailbreak packages from repo.wawona.io.
