# ADR-010: Stage renders with WebGPU (WGSL), WebGL2 fallback

## Status

Accepted (2026-12-07). Verified in Chromium: `navigator.gpu` path configures
the hero canvas (`bgra8unorm`, WebGPU context present, no WebGL2 on that
canvas). Boot awaits shared device (`gpu.rs` + `stage.wgsl`); else WebGL2
(`stage.frag`). xtask sets `--cfg=web_sys_unstable_apis` for the wasm stage
build.

## Context

The landing `wawona-stage` module historically used WebGL2 + GLSL ES 3.00. Product graphics policy prefers WebGPU / wgpu + WGSL, with WebGL2 only as a compatibility fallback (same idea as wgpu's `webgl` feature).

The site stays on the custom Rust SSG + wasm-bindgen stage. Trunk is not the site builder.

## Decision

1. Author the stage effect in **WGSL** (`crates/stage/src/shaders/stage.wgsl`).
2. Prefer a **WebGPU** device when `navigator.gpu` is available.
3. Fall back to the existing **WebGL2** path when WebGPU is missing or fails.
4. Keep the SSG HTML prerendered; the stage only enhances.

## Consequences

- Hero GPU work throttles after scroll past the hero (`u_amp`).
- Browser proof must exercise both paths when possible.
- Do not rewrite the whole site to Trunk / raw WebGL-only.
