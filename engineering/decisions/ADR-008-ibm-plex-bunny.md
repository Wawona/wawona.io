# ADR-008: Self-hosted IBM Plex (latin woff2)

**Status:** Accepted (supersedes Bunny CDN draft)  
**Date:** 2026-12-07

## Decision

Ship latin **IBM Plex Sans + Mono** (400/700) as `static/fonts/*.woff2`, copy into `dist/fonts/`, load via `@font-face` + `font-display: swap` in `alpha_shell.css`.

## Why

Alpha Swiss rail needs a real grotesque + mono pair. Self-host keeps first paint on same origin (perf), works offline in preview, and avoids a third-party font CDN dependency.

## Tradeoffs

- ~75 KB woff2 in the artifact (acceptable vs layout CLS from late CDN).
- Latin subset only; non-latin falls back to Helvetica / system mono.

## Alternatives rejected

- Bunny / Google CDN (privacy + extra RTT).
- system-ui only (weak typography hierarchy).
