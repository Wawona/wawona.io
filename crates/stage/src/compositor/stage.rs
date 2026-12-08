//! The mini-compositor on the landing page.
//!
//! Windows are real DOM (`section.win`), so their text is selectable and a
//! screen reader can walk them. This module owns where they are: it reads
//! the queued input, advances each window's springs, and writes one
//! transform per window per frame. A WebGL2 canvas underneath draws the
//! glass edges and shadows for the same rectangles.

use wasm_bindgen::prelude::*;
use wasm_bindgen::JsCast;
use web_sys::{
    Element, HtmlCanvasElement, HtmlElement, IntersectionObserver, IntersectionObserverEntry,
    KeyboardEvent, PointerEvent,
};

use super::protocol::{arrow_code, Line, Wire};
use super::window::{Phase, Rect, Stack, Win};
use crate::components::terminal::Terminal;
use crate::dom;
use crate::input::{self, Action, Input, MachineAct};
use crate::render::{Surface, Uniforms};
use crate::shaders::{Layer, MAX_WINDOWS};

/// Arrow key step in CSS px.
const NUDGE: f32 = 16.0;
/// Corner radius of a window in CSS px. Matches `--r-3`.
const RADIUS: f32 = 16.0;
/// Device pixel ratio cap for the glass layer. Blur hides the difference.
const GLASS_DPR: f32 = 1.5;
const DEMO_DPR: f32 = 2.0;
const FPS_EVERY_MS: f64 = 500.0;

pub const SLOT_GLASS: usize = 1;
pub const SLOT_DEMO: usize = 2;

struct View {
    el: HtmlElement,
    dock: Option<HtmlElement>,
    win: Win,
    focus: bool,
    drag: bool,
    max: bool,
    min: bool,
    /// Last values written to the element, to skip redundant style writes.
    transform: String,
    opacity: String,
    z: usize,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum MachineKind {
    /// Controls the shader-demo window on this page.
    Demo,
    /// Placeholder row: Start stays disabled.
    Stub,
}

struct Machine {
    kind: MachineKind,
    toggle: Option<Element>,
    focus: Option<Element>,
    state: Option<Element>,
    name: String,
    running: bool,
}

/// What the stage did this frame.
#[derive(Default)]
pub struct Report {
    /// A window moved or changed state: the glass layer is stale.
    pub changed: bool,
    /// Damaged rectangles in viewport CSS px, keyed by window.
    pub damage: Vec<(u32, [f32; 4])>,
}

pub struct Stage {
    root: Element,
    wins: Vec<View>,
    stack: Stack,
    wire: Wire,
    term: Terminal,
    machines: Vec<Machine>,
    glass: Option<Surface>,
    demo: Option<Surface>,
    demo_owner: Option<usize>,
    demo_fps: Option<Element>,
    demo_time: f32,
    demo_drawn: bool,
    fps_at: f64,
    visible: bool,
    drag: Option<usize>,
    /// Stage box in viewport CSS px.
    rect: [f32; 4],
    /// Windows changed since the glass layer was last drawn.
    stale: bool,
}

impl Stage {
    /// `gl` is false when the backdrop could not get a WebGL2 context. The
    /// windows still work; they keep their CSS glass.
    pub fn boot(gl: bool, now_ms: f64) -> Option<Stage> {
        let root = dom::query(".stage[data-stage-root]")?;
        let mut wins = Vec::new();
        for (i, el) in dom::query_all_in(&root, "[data-win]").into_iter().enumerate() {
            let Some(html) = dom::html(&el) else {
                continue;
            };
            let name = el.get_attribute("data-win").unwrap_or_default();
            let dock = dom::query_in(&root, &format!("[data-dock=\"{name}\"]")).and_then(|d| dom::html(&d));
            wire_window(i, &html, dock.as_ref());
            let home = measure(&html);
            wins.push(View {
                el: html,
                dock,
                win: Win::new(home),
                focus: false,
                drag: false,
                max: false,
                min: false,
                transform: String::new(),
                opacity: String::new(),
                z: 0,
            });
        }
        if wins.is_empty() {
            return None;
        }

        let machines = dom::query_all_in(&root, "[data-machine-row]")
            .into_iter()
            .enumerate()
            .filter_map(|(i, row)| {
                let kind = match row.get_attribute("data-machine-kind").as_deref() {
                    Some("demo") => MachineKind::Demo,
                    _ => MachineKind::Stub,
                };
                let toggle = dom::query_in(&row, "[data-machine-act=\"toggle\"]");
                let focus = dom::query_in(&row, "[data-machine-act=\"focus\"]");
                let name = toggle
                    .as_ref()
                    .and_then(|b| b.get_attribute("data-machine"))
                    .or_else(|| row.get_attribute("data-machine"))
                    .unwrap_or_default();
                let running = toggle
                    .as_ref()
                    .and_then(|b| b.get_attribute("aria-pressed"))
                    .as_deref()
                    == Some("true");
                if let Some(btn) = &toggle {
                    if kind == MachineKind::Demo {
                        input::listen(btn, "click", move |_| {
                            input::push(Input::Machine {
                                idx: i,
                                act: MachineAct::Toggle,
                            });
                        });
                    }
                }
                if let Some(btn) = &focus {
                    input::listen(btn, "click", move |_| {
                        input::push(Input::Machine {
                            idx: i,
                            act: MachineAct::Focus,
                        });
                    });
                }
                Some(Machine {
                    kind,
                    toggle,
                    focus,
                    state: dom::query_in(&row, "[data-machine-state]"),
                    name,
                    running,
                })
            })
            .collect();

        let canvas = |sel: &str| {
            dom::query_in(&root, sel).and_then(|c| c.dyn_into::<HtmlCanvasElement>().ok())
        };
        let glass = gl
            .then(|| canvas("canvas[data-stage-canvas]"))
            .flatten()
            .and_then(|c| Surface::new(c, Layer::Glass, SLOT_GLASS));
        let demo = gl
            .then(|| canvas("canvas[data-demo-canvas]"))
            .flatten()
            .and_then(|c| Surface::new(c, Layer::Demo, SLOT_DEMO));
        let demo_owner = demo.as_ref().and_then(|d| {
            let host = d.canvas().closest("[data-win]").ok().flatten()?;
            wins.iter().position(|v| { let el: &Element = &v.el; *el == host })
        });
        if demo.is_some() {
            dom::set_class(&root, "has-demo", true);
        }
        // The shader paints the panes, so the stylesheet drops its own glass.
        dom::set_class(&root, "has-glass", glass.is_some());

        watch_visibility(&root);

        let term = Terminal::attach(&root);
        term.print(&Wire::boot(), now_ms);

        let count = wins.len();
        let mut stage = Stage {
            rect: dom::rect(&root),
            demo_fps: dom::query_in(&root, "[data-demo-fps]"),
            root,
            wins,
            stack: Stack::new(count),
            wire: Wire::default(),
            term,
            machines,
            glass,
            demo,
            demo_owner,
            demo_time: 0.0,
            demo_drawn: false,
            fps_at: f64::MIN,
            visible: true,
            drag: None,
            stale: true,
        };
        // The window authored last in the markup starts focused.
        stage.stack.activate(count - 1);
        Some(stage)
    }

    pub fn visible(&self) -> bool {
        self.visible
    }

    pub fn has_glass(&self) -> bool {
        self.glass.is_some()
    }

    pub fn gl_lost(&mut self, slot: usize) {
        match slot {
            SLOT_GLASS => {
                self.glass.iter_mut().for_each(Surface::on_lost);
                dom::set_class(&self.root, "has-glass", false);
            }
            SLOT_DEMO => {
                self.demo.iter_mut().for_each(Surface::on_lost);
                dom::set_class(&self.root, "has-demo", false);
            }
            _ => {}
        }
    }

    pub fn gl_restored(&mut self, slot: usize) {
        match slot {
            SLOT_GLASS => {
                self.glass.iter_mut().for_each(Surface::on_restored);
                dom::set_class(&self.root, "has-glass", self.glass.is_some());
            }
            SLOT_DEMO => {
                self.demo.iter_mut().for_each(Surface::on_restored);
                dom::set_class(&self.root, "has-demo", self.demo.is_some());
            }
            _ => {}
        }
        self.stale = true;
        self.demo_drawn = false;
    }

    /// Apply one queued input.
    pub fn handle(&mut self, input: Input, now_ms: f64, reduced: bool) {
        let t = now_ms as u32;
        match input {
            Input::Down { win, x, y, drag } => {
                if self.wins.get(win).is_none_or(|v| v.win.docked()) {
                    return;
                }
                self.activate(win, now_ms);
                if drag {
                    let (lx, ly) = (x - self.rect[0], y - self.rect[1]);
                    if self.wins[win].win.begin_drag(lx, ly) {
                        self.drag = Some(win);
                        let lines = self.wire.drag_begin(win, t);
                        self.term.print(&lines, now_ms);
                    }
                }
            }
            Input::Up { cancel } => {
                let Some(win) = self.drag.take() else {
                    return;
                };
                if self.wins[win].win.end_drag(!reduced && !cancel) {
                    let lines = self.wire.drag_end(t);
                    self.term.print(&lines, now_ms);
                }
            }
            Input::Act { win, act } => self.act(win, act, now_ms),
            Input::Dock { win } => self.reopen(win, now_ms),
            Input::Key { win, dx, dy } => {
                let Some(v) = self.wins.get_mut(win) else {
                    return;
                };
                if v.win.phase != Phase::Mapped {
                    return;
                }
                v.win.nudge(dx as f32 * NUDGE, dy as f32 * NUDGE);
                let lines = self.wire.key(t, arrow_code(dx, dy));
                self.term.print(&lines, now_ms);
            }
            Input::FocusIn { win } => {
                if self.wins.get(win).is_some_and(|v| !v.win.docked()) {
                    self.activate(win, now_ms);
                }
            }
            Input::StageVisible(on) => {
                self.visible = on;
                self.stale = true;
            }
            Input::Machine { idx, act } => match act {
                MachineAct::Toggle => self.toggle_machine(idx, now_ms),
                MachineAct::Focus => self.focus_machine(idx, now_ms),
            },
            _ => {}
        }
    }

    fn activate(&mut self, win: usize, now_ms: f64) {
        if let Some(prev) = self.stack.activate(win) {
            let (w, h) = self.size(win);
            let lines = self.wire.focus(prev, win, w, h);
            self.term.print(&lines, now_ms);
        }
        self.stale = true;
    }

    fn size(&self, win: usize) -> (u32, u32) {
        let home = self.wins[win].win.home;
        (home.w.round() as u32, home.h.round() as u32)
    }

    fn act(&mut self, win: usize, act: Action, now_ms: f64) {
        if self.wins.get(win).is_none_or(|v| v.win.docked()) {
            return;
        }
        if self.drag == Some(win) {
            self.drag = None;
        }
        let stage_size = (self.rect[2].round() as u32, self.rect[3].round() as u32);
        let home_size = self.size(win);
        let v = &mut self.wins[win];
        let lines = match act {
            Action::Maximize => {
                if v.win.maximize() {
                    self.wire.maximize(win, stage_size.0, stage_size.1)
                } else if v.win.restore() {
                    self.wire.restore(win, home_size.0, home_size.1)
                } else {
                    Vec::new()
                }
            }
            Action::Minimize | Action::Close => {
                let closed = act == Action::Close;
                v.win.restore();
                v.win.set_phase(Phase::Docked { closed });
                let wins = &self.wins;
                self.stack.release(win, |w| !wins[w].win.docked());
                if closed {
                    Wire::close(win)
                } else {
                    Wire::minimize(win)
                }
            }
        };
        self.term.print(&lines, now_ms);
        self.stale = true;
    }

    fn reopen(&mut self, win: usize, now_ms: f64) {
        let Some(v) = self.wins.get_mut(win) else {
            return;
        };
        let Phase::Docked { closed } = v.win.phase else {
            return;
        };
        v.win.set_phase(Phase::Mapped);
        if let Some(d) = &v.dock {
            d.set_hidden(true);
        }
        // Visible before focus: a hidden element cannot take it.
        v.min = false;
        dom::set_class(&v.el, "is-min", false);
        let _ = v.el.focus();
        let (w, h) = self.size(win);
        let lines = self.wire.reopen(win, closed, w, h);
        self.term.print(&lines, now_ms);
        self.activate(win, now_ms);
    }

    fn toggle_machine(&mut self, i: usize, now_ms: f64) {
        let Some(m) = self.machines.get(i) else {
            return;
        };
        if !matches!(m.kind, MachineKind::Demo) {
            return;
        }
        let name = m.name.clone();
        let was_running = m.running;
        let demo = self.demo_owner;
        if was_running {
            if let Some(win) = demo {
                // Stop = park the shader demo (same path as the window close control).
                self.act(win, Action::Close, now_ms);
            }
            self.set_machine_running(i, false);
            self.term.print(
                &[Line::note(format!("{name} stopped. Shader demo is parked."))],
                now_ms,
            );
        } else {
            if let Some(win) = demo {
                self.reopen(win, now_ms);
            }
            self.set_machine_running(i, true);
            self.term.print(
                &[Line::note(format!("{name} started. Shader demo is mapped."))],
                now_ms,
            );
        }
    }

    fn focus_machine(&mut self, i: usize, now_ms: f64) {
        let Some(m) = self.machines.get(i) else {
            return;
        };
        if !matches!(m.kind, MachineKind::Demo) || !m.running {
            return;
        }
        let Some(win) = self.demo_owner else {
            return;
        };
        if self.wins.get(win).is_some_and(|v| v.win.docked()) {
            self.reopen(win, now_ms);
            self.set_machine_running(i, true);
        } else {
            self.activate(win, now_ms);
            let _ = self.wins[win].el.focus();
        }
    }

    fn set_machine_running(&mut self, i: usize, running: bool) {
        let Some(m) = self.machines.get_mut(i) else {
            return;
        };
        m.running = running;
        if let Some(btn) = &m.toggle {
            let _ = btn.set_attribute("aria-pressed", if running { "true" } else { "false" });
            btn.set_text_content(Some(if running { "Stop" } else { "Start" }));
        }
        if let Some(s) = &m.state {
            s.set_text_content(Some(if running { "Running" } else { "Stopped" }));
        }
        if let Some(f) = &m.focus {
            if running {
                let _ = f.remove_attribute("hidden");
            } else {
                let _ = f.set_attribute("hidden", "");
            }
        }
    }

    /// Keep the dither-cube Machines row in sync when the window chrome closes it.
    fn sync_demo_machine(&mut self) {
        let Some(win) = self.demo_owner else {
            return;
        };
        let docked = self.wins.get(win).is_some_and(|v| v.win.docked());
        let running = !docked;
        for i in 0..self.machines.len() {
            if matches!(self.machines[i].kind, MachineKind::Demo) && self.machines[i].running != running
            {
                self.set_machine_running(i, running);
            }
        }
    }

    /// Advance physics and write styles. Call once per animation frame.
    pub fn frame(&mut self, dt: f32, now_ms: f64, reduced: bool) -> Report {
        let mut report = Report::default();
        if !self.visible {
            return report;
        }

        // Read layout first, write styles after: one reflow per frame.
        self.rect = dom::rect(&self.root);
        let (ox, oy, out_w, out_h) = (self.rect[0], self.rect[1], self.rect[2], self.rect[3]);
        for v in &mut self.wins {
            let home = measure(&v.el);
            let h = v.win.home;
            if (home.x - h.x).abs() > 0.25
                || (home.y - h.y).abs() > 0.25
                || (home.w - h.w).abs() > 0.25
                || (home.h - h.h).abs() > 0.25
            {
                v.win.rebase(home);
                report.changed = true;
            }
        }

        if let Some(win) = self.drag {
            let (px, py) = input::pointer();
            self.wins[win].win.drag_to(px - ox, py - oy);
        }

        let focus = self.stack.focus();
        for (i, v) in self.wins.iter_mut().enumerate() {
            let tick = v.win.step(dt, out_w, out_h, reduced);
            let r = v.win.visual();
            if tick.moved {
                report.changed = true;
                report.damage.push((i as u32, [ox + r.x, oy + r.y, r.w, r.h]));
            }
            if let Some(after) = tick.settled_after {
                let lines = Wire::settled(i, r.x.round() as i32, r.y.round() as i32, (after * 1000.0) as u32);
                self.term.print(&lines, now_ms);
            }

            let style = v.el.style();
            let transform = format!(
                "translate3d({:.2}px,{:.2}px,0) scale({:.4})",
                v.win.off[0].x,
                v.win.off[1].x,
                v.win.scale()
            );
            if transform != v.transform {
                let _ = style.set_property("transform", &transform);
                v.transform = transform;
            }
            let opacity = format!("{:.3}", v.win.opacity());
            if opacity != v.opacity {
                let _ = style.set_property("opacity", &opacity);
                v.opacity = opacity;
                report.changed = true;
            }
            let z = self.stack.z(i);
            if z != v.z {
                let _ = style.set_property("z-index", &z.to_string());
                v.z = z;
                report.changed = true;
            }

            flag(&v.el, "is-focus", &mut v.focus, focus == Some(i));
            flag(&v.el, "is-drag", &mut v.drag, v.win.dragging());
            flag(&v.el, "is-max", &mut v.max, v.win.phase == Phase::Maximized);
            let hidden = v.win.hidden();
            if hidden && !v.min {
                // Hand keyboard focus to the dock entry before the window
                // leaves the tab order, so it is never dropped on <body>.
                let held = dom::document()
                    .and_then(|d| d.active_element())
                    .is_some_and(|a| v.el.contains(Some(&a)));
                if let Some(d) = &v.dock {
                    d.set_hidden(false);
                    if held {
                        let _ = d.focus();
                    }
                }
            }
            flag(&v.el, "is-min", &mut v.min, hidden);
        }

        self.sync_demo_machine();
        self.stale |= report.changed;
        report
    }

    /// Draw the glass layer if anything changed or `force` is set.
    pub fn draw_glass(&mut self, base: &Uniforms, force: bool) {
        if !self.visible || !(self.stale || force) {
            return;
        }
        let Some(glass) = self.glass.as_mut() else {
            return;
        };
        let canvas = glass.canvas();
        let box_ = dom::rect(canvas);
        if box_[2] < 1.0 || box_[3] < 1.0 {
            return;
        }
        glass.fit(box_[2], box_[3], dom::device_pixel_ratio().min(GLASS_DPR));

        let mut u = base.clone();
        let focus = self.stack.focus();
        let mut n = 0;
        for &i in self.stack.order() {
            let v = &self.wins[i];
            if v.win.hidden() || n >= MAX_WINDOWS {
                continue;
            }
            let r = v.win.visual();
            u.win[n * 4..n * 4 + 4].copy_from_slice(&[self.rect[0] + r.x, self.rect[1] + r.y, r.w, r.h]);
            u.meta[n * 4..n * 4 + 4].copy_from_slice(&[
                if focus == Some(i) { 1.0 } else { 0.0 },
                v.win.opacity(),
                if v.win.phase == Phase::Maximized { RADIUS * 0.5 } else { RADIUS * v.win.scale() },
                0.0,
            ]);
            n += 1;
        }
        u.count = n as i32;
        glass.draw(&u, [box_[0], box_[1]]);
        self.stale = false;
    }

    /// Draw the shader demo inside its window. `animate` is false under
    /// reduced motion and when shaders are off: it then draws one still.
    pub fn draw_demo(&mut self, base: &Uniforms, dt: f32, now_ms: f64, fps: u32, animate: bool) {
        if !self.visible {
            return;
        }
        let Some(demo) = self.demo.as_mut() else {
            return;
        };
        if self.demo_owner.is_some_and(|i| self.wins[i].win.hidden()) {
            return;
        }
        let canvas = demo.canvas();
        let (w, h) = (canvas.client_width() as f32, canvas.client_height() as f32);
        if w < 1.0 || h < 1.0 {
            return;
        }
        let resized = demo.fit(w, h, dom::device_pixel_ratio().min(DEMO_DPR));
        if animate {
            self.demo_time += dt;
        } else if self.demo_drawn && !resized {
            self.caption("paused", now_ms);
            return;
        }
        let mut u = base.clone();
        u.time = self.demo_time;
        u.view = [w, h];
        demo.draw(&u, [0.0, 0.0]);
        self.demo_drawn = true;
        if animate {
            self.caption(&format!("{fps} fps"), now_ms);
        }
    }

    fn caption(&mut self, text: &str, now_ms: f64) {
        if now_ms - self.fps_at < FPS_EVERY_MS {
            return;
        }
        self.fps_at = now_ms;
        if let Some(c) = &self.demo_fps {
            c.set_text_content(Some(text));
        }
    }

    /// Something outside changed what the canvases should show.
    pub fn invalidate(&mut self) {
        self.stale = true;
        self.demo_drawn = false;
    }
}

fn flag(el: &Element, class: &str, cache: &mut bool, on: bool) {
    if *cache != on {
        *cache = on;
        dom::set_class(el, class, on);
    }
}

/// Layout rectangle inside the stage, before any transform.
fn measure(el: &HtmlElement) -> Rect {
    Rect {
        x: el.offset_left() as f32,
        y: el.offset_top() as f32,
        w: el.offset_width() as f32,
        h: el.offset_height() as f32,
    }
}

fn wire_window(i: usize, el: &HtmlElement, dock: Option<&HtmlElement>) {
    input::listen(el, "pointerdown", move |e| {
        let Some(p) = e.dyn_ref::<PointerEvent>() else {
            return;
        };
        let target = e.target().and_then(|t| t.dyn_into::<Element>().ok());
        let near = |sel: &str| target.as_ref().and_then(|t| t.closest(sel).ok().flatten());
        let bar = near("[data-win-drag]");
        let drag = bar.is_some() && near("button").is_none() && p.button() == 0;
        let (x, y) = (p.client_x() as f32, p.client_y() as f32);
        if drag {
            if let Some(bar) = &bar {
                // Capture keeps the drag alive when the pointer outruns the
                // window or leaves the page.
                let _ = bar.set_pointer_capture(p.pointer_id());
            }
            e.prevent_default();
        }
        // A touch has no hover: the first position arrives with the press.
        input::set_pointer((x, y));
        input::push(Input::Down { win: i, x, y, drag });
    });
    input::listen(el, "focusin", move |_| input::push(Input::FocusIn { win: i }));
    input::listen(el, "keydown", move |e| {
        // Only when the window itself has focus, never from a control in it.
        if e.target() != e.current_target() {
            return;
        }
        let Some(k) = e.dyn_ref::<KeyboardEvent>() else {
            return;
        };
        if k.alt_key() || k.ctrl_key() || k.meta_key() {
            return;
        }
        let (dx, dy) = match k.key().as_str() {
            "ArrowLeft" => (-1, 0),
            "ArrowRight" => (1, 0),
            "ArrowUp" => (0, -1),
            "ArrowDown" => (0, 1),
            _ => return,
        };
        e.prevent_default();
        input::push(Input::Key { win: i, dx, dy });
    });

    if let Some(bar) = dom::query_in(el, "[data-win-drag]") {
        input::listen(&bar, "pointerup", |_| input::push(Input::Up { cancel: false }));
        input::listen(&bar, "pointercancel", |_| input::push(Input::Up { cancel: true }));
        input::listen(&bar, "lostpointercapture", |_| input::push(Input::Up { cancel: false }));
        input::listen(&bar, "dblclick", move |e| {
            let on_button = e
                .target()
                .and_then(|t| t.dyn_into::<Element>().ok())
                .and_then(|t| t.closest("button").ok().flatten())
                .is_some();
            if !on_button {
                input::push(Input::Act { win: i, act: Action::Maximize });
            }
        });
    }
    for button in dom::query_all_in(el, "[data-win-act]") {
        let act = match button.get_attribute("data-win-act").as_deref() {
            Some("min") => Action::Minimize,
            Some("max") => Action::Maximize,
            Some("close") => Action::Close,
            _ => continue,
        };
        input::listen(&button, "click", move |_| input::push(Input::Act { win: i, act }));
    }
    if let Some(dock) = dock {
        input::listen(dock, "click", move |_| input::push(Input::Dock { win: i }));
    }
}

/// Pause the stage while it is scrolled out of view.
fn watch_visibility(root: &Element) {
    let cb = Closure::<dyn FnMut(js_sys::Array)>::new(|entries: js_sys::Array| {
        if input::dead() {
            return;
        }
        // Entries arrive oldest first: the last one is the current state.
        let last = entries
            .iter()
            .filter_map(|e| e.dyn_into::<IntersectionObserverEntry>().ok())
            .last();
        if let Some(entry) = last {
            input::push(Input::StageVisible(entry.is_intersecting()));
        }
    });
    if let Ok(observer) = IntersectionObserver::new(cb.as_ref().unchecked_ref()) {
        observer.observe(root);
        cb.forget();
    }
}
