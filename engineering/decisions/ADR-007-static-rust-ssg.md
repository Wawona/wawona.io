# ADR-007: Replace Zola with build-time Rust SSG + optional WASM

**Status:** Accepted (engineering branch)  
**Date:** 2026-12-07  
**Agent:** A07

## Decision

Adopt a **custom Rust static site generator** (`crates/wawona-site-*`) with **optional tiny WASM** for theme/gallery/survey enhancement. Reject Leptos, Dioxus, and Yew as the site shell.

## Why

wawona.io is a document/catalog site. Laws 12 and 14 require native HTML and static discoverability. Framework hydrate bundles fight TV/watch browsers and SEO.

## Rejected

| Option | Why not primary |
|--------|-----------------|
| Leptos | App-centric; hydrate WASM risk on every page |
| Dioxus | Same; reinvent SSG inside UI framework |
| Yew | SPA-first; needs separate prerender for law 14 |

## Runtime policy

- Default: HTML + CSS; progressive enhancement.
- WASM optional on download/gallery/theme; content readable if WASM fails.
- No browser-side Base32 quantization.

## xtask verbs

`cargo xtask site colors|build|preview|test|audit|graph|iterate`

## Cutover

Keep Zola production deploy on `master` until migration parity (law 11) is green. This branch builds both until then.
