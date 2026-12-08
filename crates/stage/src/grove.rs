//! Sequoia grove placement along the page scroll.

/// Page-bottom Y in viewport CSS px for the sequoia grove.
///
/// Mobile max-scroll often stops a few dozen px short of
/// `scrollHeight - clientHeight`, which left `doc_height - scroll` just
/// below the fold so the grove needed rubber-band overscroll to appear.
/// Once the page end is in range, pin the grove to the visible bottom.
pub fn grove_ground(doc_height: f32, scroll: f32, view_h: f32) -> f32 {
    let raw = doc_height - scroll;
    let remaining = raw - view_h;
    if remaining <= 64.0 {
        (view_h + remaining.min(0.0)).max(0.0)
    } else {
        raw
    }
}

#[cfg(test)]
mod tests {
    use super::grove_ground;

    #[test]
    fn mid_page_keeps_the_grove_below_the_fold() {
        assert_eq!(grove_ground(4000.0, 200.0, 800.0), 3800.0);
    }

    #[test]
    fn short_max_scroll_pins_grove_to_the_viewport_bottom() {
        // Ideal max scroll would be 3200; mobile stopped 24px early.
        assert_eq!(grove_ground(4000.0, 3176.0, 800.0), 800.0);
    }

    #[test]
    fn overscroll_still_lifts_the_grove() {
        assert_eq!(grove_ground(4000.0, 3220.0, 800.0), 780.0);
    }
}
