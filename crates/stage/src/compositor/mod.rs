//! The toy compositor in the hero.
//!
//! [`window`] and [`protocol`] are pure state and run under `cargo test`.
//! [`stage`] binds them to the DOM and exists only in the browser build.

pub mod protocol;
pub mod window;

#[cfg(target_arch = "wasm32")]
pub mod stage;
