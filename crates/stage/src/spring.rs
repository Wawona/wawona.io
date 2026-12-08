//! Spring and glide integrators for the toy compositor.
//!
//! Pure math, no browser types, so `cargo test -p wawona-stage` covers it on
//! the host. The frame loop feeds a variable `dt`; [`substeps`] cuts it into
//! fixed slices so a 30 Hz tab and a 120 Hz display integrate the same curve.

/// Fixed integration slice in seconds.
pub const STEP: f32 = 1.0 / 240.0;

/// Longest frame the integrator accepts. A backgrounded tab resumes with a
/// huge delta; clamping keeps windows from teleporting.
pub const MAX_FRAME: f32 = 1.0 / 15.0;

/// Number of fixed slices for a frame delta, and the slice length.
pub fn substeps(dt: f32) -> (u32, f32) {
    let dt = dt.clamp(0.0, MAX_FRAME);
    if dt <= 0.0 {
        return (0, 0.0);
    }
    let n = (dt / STEP).ceil().max(1.0);
    (n as u32, dt / n)
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Tuning {
    /// Spring constant in 1/s^2.
    pub stiffness: f32,
    /// Damping in 1/s.
    pub damping: f32,
    /// Velocity decay while gliding inside the bounds, in 1/s.
    pub friction: f32,
}

impl Tuning {
    /// Window positions: quick, one small overshoot.
    pub const WINDOW: Tuning = Tuning {
        stiffness: 210.0,
        damping: 22.0,
        friction: 4.2,
    };
    /// Map and unmap scale: slightly softer.
    pub const OPEN: Tuning = Tuning {
        stiffness: 170.0,
        damping: 24.0,
        friction: 0.0,
    };
}

/// One animated scalar: position and velocity.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Axis {
    pub x: f32,
    pub v: f32,
}

impl Axis {
    pub const fn at(x: f32) -> Self {
        Axis { x, v: 0.0 }
    }

    /// Spring toward `target` for one slice.
    pub fn seek(&mut self, target: f32, t: &Tuning, h: f32) {
        let a = -t.stiffness * (self.x - target) - t.damping * self.v;
        self.v += a * h;
        self.x += self.v * h;
    }

    /// Coast with friction inside `[min, max]`. Outside, a spring pulls the
    /// value back to the nearest bound, so a thrown window bounces off the
    /// output edge instead of stopping dead.
    pub fn glide(&mut self, min: f32, max: f32, t: &Tuning, h: f32) {
        let max = max.max(min);
        if self.x < min {
            self.seek(min, t, h);
        } else if self.x > max {
            self.seek(max, t, h);
        } else {
            self.v *= (-t.friction * h).exp();
            self.x += self.v * h;
        }
    }

    pub fn settled(&self, target: f32) -> bool {
        (self.x - target).abs() < 0.25 && self.v.abs() < 4.0
    }

    pub fn resting(&self, min: f32, max: f32) -> bool {
        self.v.abs() < 4.0 && self.x >= min - 0.25 && self.x <= max.max(min) + 0.25
    }
}

/// Rubber band for a dragged value past its bounds: the further out, the
/// less the window follows the pointer.
pub fn rubber(x: f32, min: f32, max: f32, give: f32) -> f32 {
    let max = max.max(min);
    if x < min {
        min - (min - x) * give
    } else if x > max {
        max + (x - max) * give
    } else {
        x
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(mut f: impl FnMut(f32), seconds: f32, hz: f32) {
        let frames = (seconds * hz) as u32;
        for _ in 0..frames {
            let (n, h) = substeps(1.0 / hz);
            for _ in 0..n {
                f(h);
            }
        }
    }

    #[test]
    fn seek_converges_without_blowing_up() {
        let mut a = Axis::at(0.0);
        let mut peak: f32 = 0.0;
        run(
            |h| {
                a.seek(100.0, &Tuning::WINDOW, h);
                peak = peak.max(a.x);
            },
            2.0,
            60.0,
        );
        assert!(a.settled(100.0), "{a:?}");
        assert!(peak < 112.0, "overshoot {peak}");
    }

    #[test]
    fn frame_rate_does_not_change_the_curve() {
        let mut slow = Axis::at(0.0);
        let mut fast = Axis::at(0.0);
        run(|h| slow.seek(300.0, &Tuning::WINDOW, h), 0.5, 30.0);
        run(|h| fast.seek(300.0, &Tuning::WINDOW, h), 0.5, 120.0);
        assert!((slow.x - fast.x).abs() < 3.0, "{} vs {}", slow.x, fast.x);
    }

    #[test]
    fn thrown_value_returns_inside_bounds() {
        let mut a = Axis { x: 50.0, v: 4000.0 };
        run(|h| a.glide(0.0, 200.0, &Tuning::WINDOW, h), 3.0, 60.0);
        assert!(a.resting(0.0, 200.0), "{a:?}");
    }

    #[test]
    fn huge_delta_is_clamped() {
        let (n, h) = substeps(5.0);
        assert!((n as f32 * h - MAX_FRAME).abs() < 1e-4);
        assert_eq!(substeps(0.0).0, 0);
    }

    #[test]
    fn rubber_band_gives_less_than_the_pointer() {
        assert_eq!(rubber(10.0, 0.0, 100.0, 0.3), 10.0);
        assert!((rubber(-100.0, 0.0, 100.0, 0.3) - -30.0).abs() < 1e-4);
        assert!((rubber(200.0, 0.0, 100.0, 0.3) - 130.0).abs() < 1e-4);
    }
}
