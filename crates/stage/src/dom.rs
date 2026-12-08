//! Small, fallible-by-default DOM helpers. Nothing here panics: a missing
//! node yields `None` and the caller skips that feature.

use wasm_bindgen::JsCast;
use web_sys::{Document, Element, HtmlElement, Window};

use crate::settings::parse_hex;

pub fn window() -> Option<Window> {
    web_sys::window()
}

pub fn document() -> Option<Document> {
    window()?.document()
}

/// The `<html>` element. Carries the mode, theme and capability classes.
pub fn root() -> Option<Element> {
    document()?.document_element()
}

pub fn query(sel: &str) -> Option<Element> {
    document()?.query_selector(sel).ok().flatten()
}

pub fn query_in(scope: &Element, sel: &str) -> Option<Element> {
    scope.query_selector(sel).ok().flatten()
}

pub fn query_all(sel: &str) -> Vec<Element> {
    let Some(doc) = document() else {
        return Vec::new();
    };
    collect(doc.query_selector_all(sel).ok())
}

pub fn query_all_in(scope: &Element, sel: &str) -> Vec<Element> {
    collect(scope.query_selector_all(sel).ok())
}

fn collect(list: Option<web_sys::NodeList>) -> Vec<Element> {
    let Some(list) = list else {
        return Vec::new();
    };
    (0..list.length())
        .filter_map(|i| list.item(i))
        .filter_map(|n| n.dyn_into::<Element>().ok())
        .collect()
}

pub fn html(el: &Element) -> Option<HtmlElement> {
    el.clone().dyn_into::<HtmlElement>().ok()
}

pub fn set_class(el: &Element, name: &str, on: bool) {
    let _ = el.class_list().toggle_with_force(name, on);
}

pub fn set_root_class(name: &str, on: bool) {
    if let Some(r) = root() {
        set_class(&r, name, on);
    }
}

pub fn set_root_attr(name: &str, value: &str) {
    if let Some(r) = root() {
        let _ = r.set_attribute(name, value);
    }
}

/// A `#rrggbb` custom property on the root element, as linear-ish RGB 0..1.
pub fn css_color(name: &str) -> Option<[f32; 3]> {
    let style = window()?.get_computed_style(&root()?).ok().flatten()?;
    parse_hex(style.get_property_value(name).ok()?.trim())
}

pub fn stored(key: &str) -> Option<String> {
    window()?.local_storage().ok().flatten()?.get_item(key).ok().flatten()
}

pub fn store(key: &str, value: &str) {
    if let Some(s) = window().and_then(|w| w.local_storage().ok().flatten()) {
        // Private browsing can refuse writes. The setting then lasts the visit.
        let _ = s.set_item(key, value);
    }
}

pub fn media(query: &str) -> bool {
    window()
        .and_then(|w| w.match_media(query).ok().flatten())
        .is_some_and(|m| m.matches())
}

pub fn reduced_motion() -> bool {
    media("(prefers-reduced-motion: reduce)")
}

pub fn prefers_light() -> bool {
    media("(prefers-color-scheme: light)")
}

pub fn scroll_y() -> f32 {
    window().and_then(|w| w.scroll_y().ok()).unwrap_or(0.0) as f32
}

/// Full document height in CSS px.
///
/// Prefer the actual scrolling element's `scrollHeight`. Taking
/// `max(html, body)` inflated the page end past max scroll and parked the
/// sequoia grove below the fold.
pub fn doc_height() -> f32 {
    if let Some(height) = document()
        .and_then(|d| d.scrolling_element())
        .map(|el| el.scroll_height() as f32)
    {
        if height > 0.0 {
            return height;
        }
    }
    let html = root().map(|r| r.scroll_height() as f32).unwrap_or(0.0);
    let body = document()
        .and_then(|d| d.body())
        .map(|b| b.scroll_height() as f32)
        .unwrap_or(0.0);
    html.max(body)
}

pub fn device_pixel_ratio() -> f32 {
    window().map_or(1.0, |w| w.device_pixel_ratio() as f32).max(0.5)
}

/// `[x, y, w, h]` in viewport CSS px.
pub fn rect(el: &Element) -> [f32; 4] {
    let r = el.get_bounding_client_rect();
    [r.left() as f32, r.top() as f32, r.width() as f32, r.height() as f32]
}

pub fn log_error(msg: &str) {
    web_sys::console::error_1(&msg.into());
}
