//! Scroll-linked surface reveals.
//!
//! Each `[data-surface]` section behaves like a client surface: it is
//! unmapped until it scrolls into view, then it maps once and stays. The
//! small tag in its corner reports its size and the page frame time.

use wasm_bindgen::prelude::*;
use wasm_bindgen::JsCast;
use web_sys::{Element, IntersectionObserver, IntersectionObserverEntry, IntersectionObserverInit};

use crate::dom;
use crate::frame::FrameClock;
use crate::input::{self, Input};

const TAG_EVERY_MS: f64 = 500.0;

struct Item {
    el: Element,
    tag: Option<Element>,
    name: String,
    mapped: bool,
}

pub struct Reveal {
    items: Vec<Item>,
    last_ms: f64,
}

impl Reveal {
    /// Returns the component and whether reveals are active. They are only
    /// active when the observer exists, so content can never stay hidden.
    pub fn boot(view_h: f32) -> (Reveal, bool) {
        let mut items: Vec<Item> = dom::query_all("[data-surface]")
            .into_iter()
            .map(|el| Item {
                tag: dom::query_in(&el, "[data-surface-tag]"),
                name: el.get_attribute("data-surface").unwrap_or_default(),
                mapped: false,
                el,
            })
            .collect();
        if items.is_empty() {
            return (Reveal { items, last_ms: f64::MIN }, false);
        }

        let cb = Closure::<dyn FnMut(js_sys::Array)>::new(|entries: js_sys::Array| {
            if input::dead() {
                return;
            }
            for entry in entries.iter() {
                let Ok(entry) = entry.dyn_into::<IntersectionObserverEntry>() else {
                    continue;
                };
                if !entry.is_intersecting() {
                    continue;
                }
                let idx = entry
                    .target()
                    .get_attribute("data-surface-idx")
                    .and_then(|v| v.parse::<usize>().ok());
                if let Some(idx) = idx {
                    input::push(Input::Mapped { idx });
                }
            }
        });
        let opts = IntersectionObserverInit::new();
        opts.set_root_margin("0px 0px -12% 0px");
        let Ok(observer) = IntersectionObserver::new_with_options(cb.as_ref().unchecked_ref(), &opts)
        else {
            return (Reveal { items, last_ms: f64::MIN }, false);
        };
        cb.forget();

        for (i, item) in items.iter_mut().enumerate() {
            let _ = item.el.set_attribute("data-surface-idx", &i.to_string());
            // Anything already on screen is mapped without the animation,
            // so enabling reveals never blanks what the visitor is reading.
            if dom::rect(&item.el)[1] < view_h {
                item.mapped = true;
                dom::set_class(&item.el, "is-mapped", true);
                dom::set_class(&item.el, "is-instant", true);
            } else {
                observer.observe(&item.el);
            }
        }
        (Reveal { items, last_ms: f64::MIN }, true)
    }

    /// Map a surface. Returns its viewport rectangle the first time.
    pub fn map(&mut self, idx: usize) -> Option<[f32; 4]> {
        let item = self.items.get_mut(idx)?;
        if item.mapped {
            return None;
        }
        item.mapped = true;
        dom::set_class(&item.el, "is-mapped", true);
        Some(dom::rect(&item.el))
    }

    pub fn tick(&mut self, now_ms: f64, clock: &FrameClock, view_h: f32) {
        if now_ms - self.last_ms < TAG_EVERY_MS {
            return;
        }
        self.last_ms = now_ms;
        for item in &self.items {
            let (true, Some(tag)) = (item.mapped, &item.tag) else {
                continue;
            };
            let r = dom::rect(&item.el);
            if r[1] > view_h || r[1] + r[3] < 0.0 {
                continue;
            }
            tag.set_text_content(Some(&format!(
                "{} {}x{} {:.1}ms",
                item.name,
                r[2].round() as i32,
                r[3].round() as i32,
                clock.frame_ms()
            )));
        }
    }
}
