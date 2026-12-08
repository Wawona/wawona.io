//! Floating top bar: theme control.
//!
//! Shader intensity is automatic from client performance. The old mode
//! buttons stay in the markup as `hidden` and are never shown. Frame-time
//! readout is not shown to visitors.

use web_sys::Element;

use crate::dom;
use crate::frame::FrameClock;
use crate::input::{self, Input};
use crate::settings::Theme;

pub struct Topbar {
    theme: Option<Element>,
}

impl Topbar {
    /// `gl` is unused: theme still works without a canvas.
    pub fn boot(_gl: bool) -> Topbar {
        // Keep the shader group hidden. Quality tracks FPS in `App`.
        if let Some(group) = dom::query("[data-shader-modes]") {
            let _ = group.set_attribute("hidden", "");
        }
        let theme = dom::query("[data-theme-toggle]");
        if let Some(t) = &theme {
            input::listen(t, "click", |_| input::push(Input::Theme));
            let _ = t.remove_attribute("hidden");
        }
        Topbar { theme }
    }

    pub fn set_theme(&self, theme: Theme) {
        if let Some(t) = &self.theme {
            let next = theme.toggled();
            let label = match next {
                Theme::Dark => "Switch to the dark theme",
                Theme::Light => "Switch to the light theme",
                Theme::Auto => "Switch to the system theme",
            };
            let _ = t.set_attribute("aria-label", label);
            let _ = t.set_attribute("data-theme-now", theme.as_str());
        }
    }

    pub fn tick(&mut self, _now_ms: f64, _clock: &FrameClock) {}
}
