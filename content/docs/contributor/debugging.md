+++
aliases = ["docs/debugging"]
title = "Debugging"
description = "agent-device for UI. Opt-in LLDB. No osascript or screencapture."
weight = 28
date = 2026-08-13

+++

AI contributors: wire [AI + MCP](@/docs/contributor/wwn-mcp.md) (`wwn-mcp`, and on macOS often `xcodebuild` + `lldb`) before debugging with an agent.

Launching Wawona, starting a machine, and capturing UI evidence is **agent-device** on every platform, including macOS.

```text
agent-device --version
agent-device help workflow
open → snapshot -i → press/gesture → verify → close
```

Do not use `osascript` System Events clicks, `screencapture` of a window, or `open -n …/Wawona.app`. Those lose the instance lock and hit the wrong surface.

Wayland client content needs Multi-Touch. Use `press` / `gesture`, not `click --button`.

## LLDB

Build a tip first, then attach to that process (never `/Applications/Wawona.app`).

```bash
eval "$(WAWONA_TEST_REBUILD=1 cargo xtask tip macos)"
# attach LLDB / agent-device debug to $WAWONA_APP_PATH
```

Repo: [debugging.md](https://github.com/Wawona/Wawona/blob/development/docs/debugging.md).
