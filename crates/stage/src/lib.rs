//! Browser stage for wawona.io.
//!
//! The static site generator emits complete, readable HTML for every page.
//! This crate is the layer that runs on top once WebAssembly loads: a
//! dithered WebGPU backdrop (WebGL2 fallback), glass under a small
//! simulated compositor, scroll-linked surface reveals and frame telemetry.
//!
//! Layout:
//!
//! - [`spring`], [`frame`], [`settings`], [`compositor::window`],
//!   [`compositor::protocol`], [`damage`]: pure logic, tested on the host.
//! - [`shaders`]: GLSL sources and the uniform table.
//! - `dom`, `input`, `render`, `gpu`, `components`, `compositor::stage`, `app`:
//!   browser bindings, compiled for `wasm32` only.
//!
//! Event handlers never touch state. They push an `Input` onto a
//! queue and the animation frame drains it, the same shape as a compositor
//! event loop. That rules out re-entrant borrows, and a panic anywhere
//! flips the page back to its static form.

pub mod compositor;
pub mod damage;
pub mod frame;
pub mod grove;
pub mod settings;
pub mod shaders;
pub mod spring;

#[cfg(target_arch = "wasm32")]
mod app;
#[cfg(target_arch = "wasm32")]
mod components;
#[cfg(target_arch = "wasm32")]
mod dom;
#[cfg(target_arch = "wasm32")]
mod gpu;
#[cfg(target_arch = "wasm32")]
mod input;
#[cfg(target_arch = "wasm32")]
mod render;

#[cfg(target_arch = "wasm32")]
pub use app::boot;
