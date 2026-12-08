//! Damage rectangles for the debug view.
//!
//! A real compositor repaints only the regions its clients damaged. The
//! page does the same bookkeeping for its own surfaces so the "damage"
//! shader mode has something true to draw: a rectangle appears where a
//! section mapped or a window moved, then fades.

/// Seconds a rectangle stays visible.
pub const LIFE: f32 = 0.9;
pub const SLOTS: usize = 4;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
struct Slot {
    key: u32,
    /// `[x, y, w, h]` in page CSS px, so it scrolls with the content.
    rect: [f32; 4],
    /// 1 when fresh, 0 when gone.
    age: f32,
}

#[derive(Clone, Debug, Default)]
pub struct Damage {
    slots: [Slot; SLOTS],
}

impl Damage {
    /// Record damage. The same `key` reuses its slot, so a window that
    /// moves every frame occupies one rectangle, not four.
    pub fn mark(&mut self, key: u32, rect: [f32; 4]) {
        let slot = self
            .slots
            .iter()
            .position(|s| s.age > 0.0 && s.key == key)
            .unwrap_or_else(|| {
                let mut oldest = 0;
                for (i, s) in self.slots.iter().enumerate() {
                    if s.age < self.slots[oldest].age {
                        oldest = i;
                    }
                }
                oldest
            });
        self.slots[slot] = Slot { key, rect, age: 1.0 };
    }

    /// Fade by `dt` seconds. True while anything is still visible.
    pub fn step(&mut self, dt: f32) -> bool {
        let mut live = false;
        for s in &mut self.slots {
            if s.age > 0.0 {
                s.age = (s.age - dt.max(0.0) / LIFE).max(0.0);
                live |= s.age > 0.0;
            }
        }
        live
    }

    /// Rectangles in viewport px and their ages, in shader layout.
    pub fn uniforms(&self, scroll_y: f32) -> ([f32; SLOTS * 4], [f32; SLOTS]) {
        let mut rects = [0.0; SLOTS * 4];
        let mut ages = [0.0; SLOTS];
        for (i, s) in self.slots.iter().enumerate() {
            rects[i * 4] = s.rect[0];
            rects[i * 4 + 1] = s.rect[1] - scroll_y;
            rects[i * 4 + 2] = s.rect[2];
            rects[i * 4 + 3] = s.rect[3];
            ages[i] = s.age;
        }
        (rects, ages)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_key_reuses_its_slot() {
        let mut d = Damage::default();
        for i in 0..10 {
            d.mark(1, [i as f32, 0.0, 10.0, 10.0]);
        }
        let (rects, ages) = d.uniforms(0.0);
        assert_eq!(ages.iter().filter(|a| **a > 0.0).count(), 1);
        assert!(rects.contains(&9.0));
    }

    #[test]
    fn oldest_slot_is_replaced_when_full() {
        let mut d = Damage::default();
        for key in 0..SLOTS as u32 {
            d.mark(key, [key as f32 * 100.0, 0.0, 1.0, 1.0]);
            d.step(0.1);
        }
        d.mark(99, [777.0, 0.0, 1.0, 1.0]);
        let (rects, _) = d.uniforms(0.0);
        assert!(rects.contains(&777.0));
        assert!(!rects.contains(&0.0) || rects[0] == 777.0);
    }

    #[test]
    fn rectangles_expire_and_scroll_with_the_page() {
        let mut d = Damage::default();
        d.mark(1, [10.0, 500.0, 20.0, 30.0]);
        let (rects, _) = d.uniforms(120.0);
        assert_eq!(rects[1], 380.0);
        assert!(d.step(0.5));
        assert!(!d.step(0.5));
    }
}
