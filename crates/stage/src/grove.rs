//! Sequoia grove placement along the page scroll.

/// How close the grove may sit below the fold before we pin trunks to the
/// viewport bottom. Small on purpose: a full-viewport slack made the stand
/// slam onto the canvas halfway down the page.
fn end_slack(view_h: f32) -> f32 {
    (view_h * 0.2).clamp(96.0, 180.0)
}

/// Page-bottom Y in viewport CSS px for the sequoia grove.
///
/// `marker_top` / `marker_bottom` come from `.foot-grove`'s
/// `getBoundingClientRect`. That is the real page end in viewport space.
///
/// Pin only when the grove has reached (or is a hair below) the fold so
/// max scroll still shows the stand. Until then, keep the baseline on the
/// marker so trunks rise vertically into view.
pub fn grove_ground(marker_top: f32, marker_bottom: f32, view_h: f32) -> f32 {
    if view_h <= 0.0 {
        return marker_bottom.max(0.0);
    }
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
    fn grove_entering_the_fold_pins_to_the_viewport_bottom() {
        // top 920, view 800, slack 160 → pin
        assert_eq!(grove_ground(920.0, 1200.0, 800.0), 800.0);
    }

    #[test]
    fn grove_still_below_the_fold_keeps_marker_baseline() {
        // top 1200 > 800+160 → follow the marker so trunks rise with scroll
        assert_eq!(grove_ground(1200.0, 1480.0, 800.0), 1480.0);
    }

    #[test]
    fn grove_fully_in_view_still_pins_to_bottom() {
        assert_eq!(grove_ground(560.0, 800.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_pins_near_the_end() {
        // remaining = 4000-3100-800 = 100 ≤ 160
        assert_eq!(grove_ground_from_scroll(4000.0, 3100.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_still_open_keeps_page_baseline() {
        // remaining = 4000-2800-800 = 400 > 160
        assert_eq!(grove_ground_from_scroll(4000.0, 2800.0, 800.0), 1200.0);
    }

    #[test]
    fn scroll_fallback_mid_page() {
        assert_eq!(grove_ground_from_scroll(4000.0, 200.0, 800.0), 3800.0);
    }
}
