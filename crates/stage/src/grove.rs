//! Sequoia grove placement along the page scroll.

/// Page-bottom Y in viewport CSS px for the sequoia grove.
///
/// `marker_top` / `marker_bottom` come from `.foot-grove`'s
/// `getBoundingClientRect`. Follow the marker bottom so trunks rise
/// vertically with scroll. Clamp to the viewport bottom once the marker
/// crosses it so max scroll keeps the stand planted. Never pin on
/// `marker_top`: that jumped ground by the foot height and slammed the
/// grove into view.
pub fn grove_ground(_marker_top: f32, marker_bottom: f32, view_h: f32) -> f32 {
    if view_h <= 0.0 {
        return marker_bottom.max(0.0);
    }
    marker_bottom.max(view_h)
}

/// Fallback when `.foot-grove` is missing: page end from scroll metrics.
pub fn grove_ground_from_scroll(doc_height: f32, scroll: f32, view_h: f32) -> f32 {
    let raw = (doc_height - scroll).max(0.0);
    if view_h <= 0.0 {
        return raw;
    }
    raw.max(view_h)
}

#[cfg(test)]
mod tests {
    use super::{grove_ground, grove_ground_from_scroll};

    #[test]
    fn mid_page_keeps_the_grove_below_the_fold() {
        assert_eq!(grove_ground(3600.0, 3900.0, 800.0), 3900.0);
    }

    #[test]
    fn grove_rises_with_the_marker_before_the_fold() {
        assert_eq!(grove_ground(1200.0, 1480.0, 800.0), 1480.0);
    }

    #[test]
    fn grove_holds_the_viewport_bottom_once_marker_crosses() {
        // bottom 720 < view 800 → clamp, continuous with the prior frame
        assert_eq!(grove_ground(400.0, 720.0, 800.0), 800.0);
    }

    #[test]
    fn grove_fully_in_view_still_pins_to_bottom() {
        assert_eq!(grove_ground(560.0, 800.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_holds_near_the_end() {
        // raw = 4000-3200 = 800 → clamp to view
        assert_eq!(grove_ground_from_scroll(4000.0, 3200.0, 800.0), 800.0);
    }

    #[test]
    fn scroll_fallback_still_open_tracks_page_baseline() {
        assert_eq!(grove_ground_from_scroll(4000.0, 2800.0, 800.0), 1200.0);
    }

    #[test]
    fn scroll_fallback_mid_page() {
        assert_eq!(grove_ground_from_scroll(4000.0, 200.0, 800.0), 3800.0);
    }

    #[test]
    fn ground_is_continuous_across_the_fold() {
        let view = 800.0;
        let before = grove_ground(900.0, 820.0, view);
        let after = grove_ground(880.0, 800.0, view);
        let held = grove_ground(860.0, 780.0, view);
        assert_eq!(before, 820.0);
        assert_eq!(after, 800.0);
        assert_eq!(held, 800.0);
        assert!((before - after).abs() <= 20.0);
    }
}
