# Wawona.io

![Wawona Preview](static/images/wawona-screenshots/SplitPreviewWawonaio.jpg)

Public site for [Wawona](https://wawona.io/). Built with [Zola](https://www.getzola.org/).

Donate is GitHub Sponsors (amount and monthly vs one-time in the URL). Ko-fi is the alternative. No Checkout API or payment keys.

## Prerequisites

Install [Zola](https://www.getzola.org/documentation/getting-started/installation/) for your platform. CI pins **0.22.1**.

Examples:

```bash
# macOS (Homebrew)
brew install zola

# Linux (release tarball; same path CI uses)
# https://github.com/getzola/zola/releases
```

Nix is not required.

## Build

```bash
bash scripts/check-gallery-archive.sh
zola build
```

## Serve locally

```bash
bash scripts/check-gallery-archive.sh
zola serve
```

Preview defaults to `http://127.0.0.1:1111`.

### Flatpak

```bash
bash scripts/check-gallery-archive.sh
flatpak run org.getzola.zola build
bash scripts/check-gallery-archive.sh
flatpak run org.getzola.zola serve
```

## Clean

```bash
rm -rf public/
```
