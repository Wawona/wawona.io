//! Window state for the toy compositor: geometry, drag, stacking, focus.
//!
//! Pure data and math. The browser side ([`super::stage`]) measures layout,
//! feeds input, and writes the results back as CSS transforms and shader
//! uniforms.

use crate::spring::{rubber, substeps, Axis, Tuning};

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Rect {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    Mapped,
    Maximized,
    /// Minimized or closed. The dock offers it back.
    Docked { closed: bool },
}

#[derive(Clone, Copy, Debug)]
struct Drag {
    /// Pointer position minus window offset at grab time.
    grab: [f32; 2],
    /// Latest pointer position.
    pointer: [f32; 2],
    /// Smoothed pointer velocity, handed to the glide on release.
    vel: [f32; 2],
}

/// Throw speed limit in px/s. Touch flicks report absurd velocities.
const MAX_THROW: f32 = 5200.0;
/// Scale of a fully docked window. It shrinks toward this while fading.
const DOCKED_SCALE: f32 = 0.62;

#[derive(Clone, Debug)]
pub struct Win {
    /// Where CSS layout puts the window inside the output.
    pub home: Rect,
    /// Offset from home, owned by the springs.
    pub off: [Axis; 2],
    /// 0 docked, 1 mapped.
    pub open: Axis,
    pub phase: Phase,
    drag: Option<Drag>,
    /// Seconds since the last release, while the window is still coasting.
    coast: Option<f32>,
    /// Output position to spring toward: set while un-maximizing. Kept in
    /// output coordinates so a later `rebase` cannot move the target.
    goal: Option<[f32; 2]>,
    /// Output position the window had before it was maximized.
    saved: Option<[f32; 2]>,
}

impl Win {
    pub fn new(home: Rect) -> Self {
        Win {
            home,
            off: [Axis::default(); 2],
            open: Axis::at(1.0),
            phase: Phase::Mapped,
            drag: None,
            coast: None,
            goal: None,
            saved: None,
        }
    }

    pub fn dragging(&self) -> bool {
        self.drag.is_some()
    }

    pub fn docked(&self) -> bool {
        matches!(self.phase, Phase::Docked { .. })
    }

    /// Fully faded out: safe to take out of hit testing.
    pub fn hidden(&self) -> bool {
        self.docked() && self.open.x < 0.02
    }

    pub fn scale(&self) -> f32 {
        DOCKED_SCALE + (1.0 - DOCKED_SCALE) * self.open.x.clamp(0.0, 1.1)
    }

    pub fn opacity(&self) -> f32 {
        self.open.x.clamp(0.0, 1.0)
    }

    /// On-screen rectangle inside the output, after offset and scale.
    pub fn visual(&self) -> Rect {
        let s = self.scale();
        let w = self.home.w * s;
        let h = self.home.h * s;
        Rect {
            x: self.home.x + self.off[0].x + (self.home.w - w) * 0.5,
            y: self.home.y + self.off[1].x + (self.home.h - h) * 0.5,
            w,
            h,
        }
    }

    fn bounds(&self, out_w: f32, out_h: f32) -> [(f32, f32); 2] {
        [
            (-self.home.x, out_w - self.home.w - self.home.x),
            (-self.home.y, out_h - self.home.h - self.home.y),
        ]
    }

    /// Start an interactive move. Maximized and docked windows refuse.
    pub fn begin_drag(&mut self, px: f32, py: f32) -> bool {
        if self.phase != Phase::Mapped {
            return false;
        }
        self.drag = Some(Drag {
            grab: [px - self.off[0].x, py - self.off[1].x],
            pointer: [px, py],
            vel: [0.0; 2],
        });
        self.coast = None;
        self.goal = None;
        self.off[0].v = 0.0;
        self.off[1].v = 0.0;
        true
    }

    pub fn drag_to(&mut self, px: f32, py: f32) {
        if let Some(d) = self.drag.as_mut() {
            d.pointer = [px, py];
        }
    }

    /// Release. With `throw` the window keeps the pointer's momentum.
    pub fn end_drag(&mut self, throw: bool) -> bool {
        let Some(d) = self.drag.take() else {
            return false;
        };
        for i in 0..2 {
            self.off[i].v = if throw {
                d.vel[i].clamp(-MAX_THROW, MAX_THROW)
            } else {
                0.0
            };
        }
        self.coast = Some(0.0);
        true
    }

    /// Keyboard move.
    pub fn nudge(&mut self, dx: f32, dy: f32) {
        if self.phase == Phase::Mapped && self.drag.is_none() {
            self.goal = None;
            self.off[0].x += dx;
            self.off[1].x += dy;
            self.coast.get_or_insert(0.0);
        }
    }

    pub fn set_phase(&mut self, phase: Phase) {
        self.phase = phase;
        self.drag = None;
    }

    /// Fill the output. Remembers where the window was.
    pub fn maximize(&mut self) -> bool {
        if self.phase != Phase::Mapped {
            return false;
        }
        self.saved = Some([self.home.x + self.off[0].x, self.home.y + self.off[1].x]);
        self.goal = None;
        self.set_phase(Phase::Maximized);
        true
    }

    /// Leave the maximized state and spring back to the remembered spot.
    pub fn restore(&mut self) -> bool {
        if self.phase != Phase::Maximized {
            return false;
        }
        self.goal = self.saved.take();
        self.set_phase(Phase::Mapped);
        true
    }

    /// Layout moved the home rectangle (a CSS class changed). Keep the
    /// window where it is on screen and let the springs close the gap.
    pub fn rebase(&mut self, home: Rect) {
        self.off[0].x += self.home.x - home.x;
        self.off[1].x += self.home.y - home.y;
        self.home = home;
    }

    /// Advance by `dt` seconds. Returns what happened this frame.
    pub fn step(&mut self, dt: f32, out_w: f32, out_h: f32, reduced_motion: bool) -> Tick {
        let before = self.visual();
        let bounds = self.bounds(out_w, out_h);
        let clamp = |i: usize, x: f32| x.clamp(bounds[i].0, bounds[i].1.max(bounds[i].0));
        let open_target = if self.docked() { 0.0 } else { 1.0 };
        let maximized = self.phase == Phase::Maximized;
        let mut settled_after = None;
        // The restore target as an offset from the current home rectangle.
        let origin = [self.home.x, self.home.y];
        let goal_off = self.goal.map(|g| [g[0] - origin[0], g[1] - origin[1]]);

        if reduced_motion {
            self.open = Axis::at(open_target);
            if let Some(d) = self.drag.as_ref() {
                for i in 0..2 {
                    self.off[i] = Axis::at(clamp(i, d.pointer[i] - d.grab[i]));
                }
            } else {
                let goal = goal_off;
                self.goal = None;
                for i in 0..2 {
                    let target = match (maximized, goal) {
                        (true, _) => 0.0,
                        // Not clamped: the home rectangle may still be the maximized
                        // one this frame, and the next frame clamps anyway.
                        (false, Some(g)) => g[i],
                        (false, None) => clamp(i, self.off[i].x),
                    };
                    self.off[i] = Axis::at(target);
                }
                settled_after = self.coast.take();
            }
        } else {
            let (n, h) = substeps(dt);
            if let Some(d) = self.drag.as_mut() {
                if dt > 0.0 {
                    for i in 0..2 {
                        let next = rubber(d.pointer[i] - d.grab[i], bounds[i].0, bounds[i].1, 0.32);
                        let v = (next - self.off[i].x) / dt;
                        d.vel[i] += (v - d.vel[i]) * 0.45;
                        self.off[i] = Axis::at(next);
                    }
                }
            } else {
                for _ in 0..n {
                    for i in 0..2 {
                        if maximized {
                            self.off[i].seek(0.0, &Tuning::WINDOW, h);
                        } else if let Some(g) = goal_off {
                            self.off[i].seek(g[i], &Tuning::WINDOW, h);
                        } else {
                            self.off[i].glide(bounds[i].0, bounds[i].1, &Tuning::WINDOW, h);
                        }
                    }
                }
                if let Some(g) = goal_off {
                    if (0..2).all(|i| self.off[i].settled(g[i])) {
                        self.off = [Axis::at(g[0]), Axis::at(g[1])];
                        self.goal = None;
                    }
                }
                if let Some(t) = self.coast.as_mut() {
                    *t += dt;
                    let rest = self.goal.is_none()
                        && (0..2).all(|i| {
                            if maximized {
                                self.off[i].settled(0.0)
                            } else {
                                self.off[i].resting(bounds[i].0, bounds[i].1)
                            }
                        });
                    if rest {
                        settled_after = self.coast.take();
                        self.off[0].v = 0.0;
                        self.off[1].v = 0.0;
                    }
                }
            }
            for _ in 0..n {
                self.open.seek(open_target, &Tuning::OPEN, h);
            }
            if (self.open.x - open_target).abs() < 0.004 && self.open.v.abs() < 0.05 {
                self.open = Axis::at(open_target);
            }
        }

        let after = self.visual();
        let moved = (after.x - before.x).abs() > 0.05
            || (after.y - before.y).abs() > 0.05
            || (after.w - before.w).abs() > 0.05
            || (after.h - before.h).abs() > 0.05;
        Tick {
            moved,
            settled_after,
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Tick {
    /// The on-screen rectangle changed: this window is damage.
    pub moved: bool,
    /// The window came to rest this frame, this many seconds after release.
    pub settled_after: Option<f32>,
}

/// Stacking order and keyboard focus.
#[derive(Clone, Debug, Default)]
pub struct Stack {
    /// Window indices, back to front.
    order: Vec<usize>,
    focus: Option<usize>,
}

impl Stack {
    pub fn new(count: usize) -> Self {
        Stack {
            order: (0..count).collect(),
            focus: None,
        }
    }

    pub fn order(&self) -> &[usize] {
        &self.order
    }

    pub fn focus(&self) -> Option<usize> {
        self.focus
    }

    /// z-index for a window. Starts at 10 so the glass canvas (z-index 0)
    /// stays under every plate, and the focused window is always on top.
    pub fn z(&self, win: usize) -> usize {
        self.order
            .iter()
            .position(|&w| w == win)
            .map_or(0, |p| 10 + p)
    }

    /// Raise and focus. Returns the previous focus when it changed.
    pub fn activate(&mut self, win: usize) -> Option<Option<usize>> {
        if !self.order.contains(&win) {
            return None;
        }
        self.order.retain(|&w| w != win);
        self.order.push(win);
        if self.focus == Some(win) {
            return None;
        }
        Some(self.focus.replace(win))
    }

    /// Drop focus from a window that left the screen and hand it to the
    /// topmost one still mapped.
    pub fn release(&mut self, win: usize, still_mapped: impl Fn(usize) -> bool) -> Option<usize> {
        if self.focus != Some(win) {
            return self.focus;
        }
        self.focus = self
            .order
            .iter()
            .rev()
            .copied()
            .find(|&w| w != win && still_mapped(w));
        self.focus
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn win() -> Win {
        Win::new(Rect {
            x: 100.0,
            y: 50.0,
            w: 300.0,
            h: 200.0,
        })
    }

    fn run(w: &mut Win, seconds: f32) -> Vec<Tick> {
        (0..(seconds * 60.0) as u32)
            .map(|_| w.step(1.0 / 60.0, 800.0, 600.0, false))
            .collect()
    }

    #[test]
    fn drag_follows_pointer_and_reports_damage() {
        let mut w = win();
        assert!(w.begin_drag(200.0, 60.0));
        w.drag_to(260.0, 100.0);
        let t = w.step(1.0 / 60.0, 800.0, 600.0, false);
        assert!(t.moved);
        assert!((w.off[0].x - 60.0).abs() < 0.01);
        assert!((w.off[1].x - 40.0).abs() < 0.01);
    }

    #[test]
    fn thrown_window_stays_on_the_output() {
        let mut w = win();
        w.begin_drag(0.0, 0.0);
        for i in 1..=6 {
            w.drag_to(i as f32 * 90.0, 0.0);
            w.step(1.0 / 60.0, 800.0, 600.0, false);
        }
        assert!(w.end_drag(true));
        let ticks = run(&mut w, 4.0);
        let v = w.visual();
        assert!(v.x >= -0.5 && v.x + v.w <= 800.5, "{v:?}");
        assert!(ticks.iter().any(|t| t.settled_after.is_some()));
        assert!(!ticks.last().unwrap().moved);
    }

    #[test]
    fn drag_past_the_edge_rubber_bands() {
        let mut w = win();
        w.begin_drag(0.0, 0.0);
        w.drag_to(-1000.0, 0.0);
        w.step(1.0 / 60.0, 800.0, 600.0, false);
        // Bound is -100; the window gives a little but far less than 1000.
        assert!(w.off[0].x < -100.0 && w.off[0].x > -500.0, "{}", w.off[0].x);
    }

    #[test]
    fn docking_fades_and_shrinks() {
        let mut w = win();
        w.set_phase(Phase::Docked { closed: false });
        run(&mut w, 2.0);
        assert!(w.hidden());
        assert!(w.scale() < 0.65);
        w.set_phase(Phase::Mapped);
        run(&mut w, 2.0);
        assert!(!w.hidden());
        assert!((w.opacity() - 1.0).abs() < 0.01);
    }

    #[test]
    fn maximized_window_refuses_drag_and_centers() {
        let mut w = win();
        w.off[0].x = 80.0;
        w.set_phase(Phase::Maximized);
        assert!(!w.begin_drag(0.0, 0.0));
        run(&mut w, 2.0);
        assert!(w.off[0].x.abs() < 0.5);
    }

    #[test]
    fn reduced_motion_moves_without_springs() {
        let mut w = win();
        w.begin_drag(0.0, 0.0);
        w.drag_to(5000.0, 0.0);
        w.step(1.0 / 60.0, 800.0, 600.0, true);
        assert!((w.off[0].x - 400.0).abs() < 0.01, "{}", w.off[0].x);
        w.end_drag(false);
        let t = w.step(1.0 / 60.0, 800.0, 600.0, true);
        assert!(t.settled_after.is_some());
        w.set_phase(Phase::Docked { closed: true });
        w.step(1.0 / 60.0, 800.0, 600.0, true);
        assert!(w.hidden());
    }

    #[test]
    fn maximize_then_restore_returns_to_the_same_spot() {
        let mut w = win();
        w.off[0].x = 120.0;
        w.off[1].x = 40.0;
        assert!(w.maximize());
        // Layout now fills the output; the window must not jump.
        let seen = w.visual();
        w.rebase(Rect { x: 0.0, y: 0.0, w: 800.0, h: 600.0 });
        assert!((w.home.x + w.off[0].x - seen.x).abs() < 0.01);
        run(&mut w, 2.0);
        assert!(w.off[0].x.abs() < 0.5 && w.off[1].x.abs() < 0.5);
        assert!(w.restore());
        w.rebase(Rect { x: 100.0, y: 50.0, w: 300.0, h: 200.0 });
        run(&mut w, 2.0);
        assert!((w.off[0].x - 120.0).abs() < 0.5, "{}", w.off[0].x);
        assert!((w.off[1].x - 40.0).abs() < 0.5);
        assert!(!w.restore());
    }

    #[test]
    fn restore_survives_a_late_rebase() {
        // The browser reports the un-maximized layout one frame after the
        // restore, so the target has to hold across that rebase.
        for reduced in [false, true] {
            let mut w = win();
            let spot = w.visual();
            assert!(w.maximize());
            w.rebase(Rect { x: 0.0, y: 0.0, w: 800.0, h: 600.0 });
            for _ in 0..120 {
                w.step(1.0 / 60.0, 800.0, 600.0, reduced);
            }
            assert!(w.restore());
            w.step(1.0 / 60.0, 800.0, 600.0, reduced);
            w.rebase(Rect { x: 100.0, y: 50.0, w: 300.0, h: 200.0 });
            for _ in 0..120 {
                w.step(1.0 / 60.0, 800.0, 600.0, reduced);
            }
            let back = w.visual();
            assert!((back.x - spot.x).abs() < 0.5, "{} vs {}", back.x, spot.x);
            assert!((back.y - spot.y).abs() < 0.5, "{} vs {}", back.y, spot.y);
        }
    }

    #[test]
    fn stack_raises_and_hands_focus_back() {
        let mut s = Stack::new(3);
        assert_eq!(s.activate(0), Some(None));
        assert_eq!(s.order(), &[1, 2, 0]);
        assert_eq!(s.activate(2), Some(Some(0)));
        assert_eq!(s.activate(2), None);
        assert_eq!(s.z(2), 12);
        assert_eq!(s.release(2, |_| true), Some(0));
        assert_eq!(s.release(0, |w| w == 1), Some(1));
        assert_eq!(s.activate(9), None);
    }
}
