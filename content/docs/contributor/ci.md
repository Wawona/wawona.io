+++
aliases = ["docs/ci"]
title = "CI"
description = "development vs master. Gate vs Ship. No secret procedures."
weight = 29
date = 2026-08-13

+++

Work lands on **`development`**. **`master`** is the green/release branch. Those are the only long-lived branches; delete feature tips after merge.

## Gates (required on development before promote)

- **Verification report** (`verify-all.yml`)
- **Gate: packages** (`nix.yml`)
- **Gate: products** (`device-gate.yml`): Apple/Android via `cargo xtask` over Exact bun hosts (no `Wawona.xcodeproj` / root Gradle)
- **Gate: WLCS conformance** (`wlcs.yml`): headless Wayland protocol conformance tests via `wawona-wlcs` and WLCS test runner.

## Ship (master only)

- **Ship: beta (stores)** on push to `master`: TestFlight + Play internal (`Wawona-{calver}-{platform}-{arch}-{build}.{ext}`)
- **Ship: GitHub assets** on `v*` tags: `Wawona-{calver}-{platform}-{arch}.{ext}` (dmg / ipa / apk / AppImage)

See [Prebuilt binary naming](@/docs/contributor/prebuilt-naming.md). Do not treat Ship workflows as development gates. Do not ship stores from `development`.

Promote with a fast-forward of a green tip. Never force-push `master` or `development`.

Secrets stay in `docs/maintainers/secrets.md` (not on this site). Full matrix: [ci.md](https://github.com/Wawona/Wawona/blob/development/docs/ci.md).
