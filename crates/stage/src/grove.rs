//! Sequoia grove placement along the page scroll.

/// Slack past the fold before the grove is treated as "at the bottom".
/// Mobile and desktop both undershoot `scrollHeight - clientHeight`, so a
/// small threshold still left trunks below the visible edge.
const END_SLACK_PX: f32 = 280.0;

/// Page-bottom Y in viewport CSS px for the sequoia grove.
///
/// `marker_top` / `marker_bottom` come from `.foot-grove`'s
/// `getBoundingClientRect`. That is the real page end in viewport space.
/// Arithmetic on `scrollHeight - scrollY` drifts when html/body disagree
/// or when the browser refuses the last few dozen CSS px of scroll.
///
/// Once the grove spacer has reached the fold (within [`END_SLACK_PX`]),
/// pin trunks to the visible bottom so max scroll shows the trees without
/// rubber-band overscroll. Overscroll may still lift them above that edge.
pub fn grove_ground(marker_top: f32, marker_bottom: f32, view_h: f32) -> f32 {
    if view_h <= 0.0 {
        return marker_bottom.max(0.0);
    }
    if marker_top <= view_h + END_SLACK_PX {
        marker_bottom.min(view_h).max(0.0)
    } else {
        marker_bottom.max(0.0)
    }
}

/// Fallback when `.foot-grove` is missing: page end from scroll metrics.
pub fn grove_ground_from_scroll(doc_height: f32, scroll: f32, view_h: f32) -> f32 {
    let raw = doc_height - scroll;
    grove_ground(raw - view_h.max(1.0), raw, view_h)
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
        // Grove spacer sits 120px past the fold; pin trunks to view_h.
        assert_eq!(grove_ground(920.0, 1200.0, 800.0), 800.0);
    }

    #[test]
    fn large_desktop_undershoot_still_pins() {
        // 200px short of the page end used to miss the old 64px gate.
        assert_eq!(grove_ground(1000.0, 1280.0, 800.0), 800.0);
    }

    #[test]
    fn overscroll_still_lifts_the_grove() {
        assert_eq!(grove_ground(560.0, 780.0, 800.0), 780.0);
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
