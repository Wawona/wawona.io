//! Frame clock for the `requestAnimationFrame` loop.

/// Tracks the delta between animation frames and a smoothed frame time for
/// the telemetry badge in the top bar.
#[derive(Debug, Default)]
pub struct FrameClock {
    last_ms: Option<f64>,
    ema_ms: f32,
    frames: u64,
}

impl FrameClock {
    /// Feed the timestamp `requestAnimationFrame` passes in. Returns the
    /// delta in seconds, 0 for the first frame.
    pub fn tick(&mut self, now_ms: f64) -> f32 {
        let dt_ms = match self.last_ms {
            Some(prev) => (now_ms - prev).max(0.0) as f32,
            None => 0.0,
        };
        self.last_ms = Some(now_ms);
        self.frames += 1;
        // Ignore pauses (tab switch, debugger) so the badge reports the
        // display cadence instead of one giant frame.
        if dt_ms > 0.0 && dt_ms < 250.0 {
            self.ema_ms = if self.ema_ms == 0.0 {
                dt_ms
            } else {
                self.ema_ms + (dt_ms - self.ema_ms) * 0.08
            };
        }
        dt_ms / 1000.0
    }

    pub fn frame_ms(&self) -> f32 {
        self.ema_ms
    }

    pub fn frames(&self) -> u64 {
        self.frames
    }

    /// Text for the top bar, for example `8.3ms // WASM`.
    pub fn label(&self) -> String {
        if self.ema_ms <= 0.0 {
            "--.-ms // WASM".to_string()
        } else {
            format!("{:.1}ms // WASM", self.ema_ms)
        }
    }

    pub fn fps(&self) -> u32 {
        if self.ema_ms <= 0.0 {
            0
        } else {
            (1000.0 / self.ema_ms).round() as u32
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn steady_120hz_reads_about_eight_ms() {
        let mut c = FrameClock::default();
        let mut t = 1000.0;
        for _ in 0..240 {
            c.tick(t);
            t += 1000.0 / 120.0;
        }
        assert!((c.frame_ms() - 8.33).abs() < 0.1, "{}", c.frame_ms());
        assert_eq!(c.fps(), 120);
        assert_eq!(c.label(), "8.3ms // WASM");
    }

    #[test]
    fn pause_does_not_poison_the_average() {
        let mut c = FrameClock::default();
        c.tick(0.0);
        c.tick(16.6);
        c.tick(9000.0);
        assert!(c.frame_ms() < 20.0);
        assert_eq!(FrameClock::default().label(), "--.-ms // WASM");
    }
}
