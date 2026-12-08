//! Sequoia grove placement along the page scroll.

/// How far past the fold the grove may sit before we still pin it.
/// One full viewport covers mobile URL-bar and desktop short-scroll miss.
fn end_slack(view_h: f32) -> f32 {
    view_h.max(280.0)
}

/// Page-bottom Y in viewport CSS px for the sequoia grove.
///
/// `marker_top` / `marker_bottom` come from `.foot-grove`'s
/// `getBoundingClientRect`. That is the real page end in viewport space.
///
/// When the grove is anywhere near the fold, pin trunks to the visible
/// bottom so max scroll shows the stand without rubber-band overscroll.
pub fn grove_ground(marker_top: f32, marker_bottom: f32, view_h: f32) -> f32 {
    if view_h <= 0.0 {
        return marker_bottom.max(0.0);
    }
    // Pin as soon as the grove is within ~one viewport of the fold.
    // Undershoot of max-scroll used to leave trunks below the canvas.
    if marker_top <= view_h + end_slack(view_h) {
        view_h
    } else {
        marker_bottom.max(0.0)
    }
}

/// Fallback when `.foot-grove` is missing: page end from scroll metrics.
pub fn grove_ground_from_scroll(doc_height: f32, scroll: f32, view_h: f32) -> f32 {
    let raw = doc_height - scroll;
    let remaining = raw - view_h;
    if remaining <= end_slack(view_h) {
        view_h
    } else {
        raw.max(0.0)
    }
}

#[cfg(test)]
mod tests {
    use super::{grove_ground, grove_ground_from_scroll};

    #[test]
    fn mid_page_keeps_the_grove_below_the_fold() {
        assert_eq!(grove_ground(3600.0, 3900.0, 800.0), 3900.0);
    }

    #[test]
    fn short_max_scroll_pins_grove_to_the_viewport_bottom() {
        assert_eq!(grove_ground(920.0, 1200.0, 800.0), 800.0);
    }

    #[test]
    fn large_desktop_undershoot_still_pins() {
        assert_eq!(grove_ground(1000.0, 1280.0, 800.0), 800.0);
    }

    #[test]
    fn grove_fully_in_view_still_pins_to_bottom() {
        assert_eq!(grove_ground(560.0, 800.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_pins_near_the_end() {
        assert_eq!(grove_ground_from_scroll(4000.0, 3100.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_mid_page() {
        assert_eq!(grove_ground_from_scroll(4000.0, 200.0, 800.0), 3800.0);
    }
}
