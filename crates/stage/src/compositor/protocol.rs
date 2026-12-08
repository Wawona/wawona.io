//! Wire log for the toy compositor.
//!
//! The terminal window in the hero prints what a `WAYLAND_DEBUG=1` client
//! would print while the visitor drags, focuses and closes windows. Requests
//! (client to compositor) carry the ` -> ` marker, events do not, and notes
//! are compositor-side remarks. Object ids are stable per window so the log
//! reads like one continuous session.

pub const COMPOSITOR: u32 = 4;
pub const WM_BASE: u32 = 6;
pub const SEAT: u32 = 7;
pub const POINTER: u32 = 12;
pub const KEYBOARD: u32 = 13;

/// evdev code for the left mouse button.
pub const BTN_LEFT: u32 = 272;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Dir {
    /// Compositor to client.
    Event,
    /// Client to compositor.
    Request,
    /// Not on the wire: something the compositor did.
    Note,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Line {
    pub dir: Dir,
    pub text: String,
}

impl Line {
    pub fn ev(text: String) -> Self {
        Line { dir: Dir::Event, text }
    }
    pub fn req(text: String) -> Self {
        Line { dir: Dir::Request, text }
    }
    pub fn note(text: String) -> Self {
        Line { dir: Dir::Note, text }
    }

    /// One printed row in Wawona log form:
    /// `YYYY-MM-DD HH:MM:SS [COMPONENT] …`
    pub fn render(&self, at_ms: f64) -> String {
        let stamp = wall_stamp(at_ms);
        match self.dir {
            Dir::Event => format!("{stamp} [WAYLAND] {}", self.text),
            Dir::Request => format!("{stamp} [WAYLAND] -> {}", self.text),
            Dir::Note => format!("{stamp} [COMPOSITOR] {}", self.text),
        }
    }
}

/// Format a monotonic demo clock as a wall-style stamp for the toy log.
/// The date is fixed so the prerendered HTML and the live stage match.
fn wall_stamp(at_ms: f64) -> String {
    let total = (at_ms.max(0.0) / 1000.0) as u64;
    let h = (total / 3600) % 24;
    let m = (total / 60) % 60;
    let s = total % 60;
    format!("2026-12-07 {h:02}:{m:02}:{s:02}")
}

/// Protocol object ids owned by one toy window.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Ids {
    pub surface: u32,
    pub xdg_surface: u32,
    pub toplevel: u32,
}

pub fn ids(win: usize) -> Ids {
    let base = 20 + 3 * win as u32;
    Ids {
        surface: base,
        xdg_surface: base + 1,
        toplevel: base + 2,
    }
}

/// Arrow keys as evdev codes: (dx, dy) to code.
pub fn arrow_code(dx: i32, dy: i32) -> u32 {
    match (dx.signum(), dy.signum()) {
        (-1, _) => 105,
        (1, _) => 106,
        (_, -1) => 103,
        _ => 108,
    }
}

/// Serial counter plus the line builders.
#[derive(Debug)]
pub struct Wire {
    serial: u32,
}

impl Default for Wire {
    fn default() -> Self {
        Wire { serial: 400 }
    }
}

impl Wire {
    fn next(&mut self) -> u32 {
        self.serial += 1;
        self.serial
    }

    /// Registry handshake shown when the stage boots. Interface versions
    /// match the generated protocol table in the docs.
    pub fn boot() -> Vec<Line> {
        vec![
            Line::req("wl_display@1.get_registry(new id wl_registry@2)".into()),
            Line::ev("wl_registry@2.global(1, \"wl_compositor\", 6)".into()),
            Line::ev("wl_registry@2.global(2, \"wl_shm\", 2)".into()),
            Line::ev("wl_registry@2.global(3, \"xdg_wm_base\", 6)".into()),
            Line::ev("wl_registry@2.global(4, \"wl_seat\", 9)".into()),
            Line::ev("wl_registry@2.global(5, \"zwp_linux_dmabuf_v1\", 4)".into()),
            Line::note("Three toplevels are mapped. Drag one to watch the wire.".into()),
        ]
    }

    pub fn focus(&mut self, from: Option<usize>, to: usize, w: u32, h: u32) -> Vec<Line> {
        let mut out = Vec::with_capacity(3);
        if let Some(prev) = from {
            let s = self.next();
            out.push(Line::ev(format!(
                "wl_keyboard@{KEYBOARD}.leave({s}, wl_surface@{})",
                ids(prev).surface
            )));
        }
        let t = ids(to);
        let s = self.next();
        out.push(Line::ev(format!(
            "wl_keyboard@{KEYBOARD}.enter({s}, wl_surface@{}, array[0])",
            t.surface
        )));
        out.push(Line::ev(format!(
            "xdg_toplevel@{}.configure({w}, {h}, [activated])",
            t.toplevel
        )));
        out
    }

    pub fn drag_begin(&mut self, win: usize, time_ms: u32) -> Vec<Line> {
        let s = self.next();
        vec![
            Line::ev(format!(
                "wl_pointer@{POINTER}.button({s}, {time_ms}, {BTN_LEFT}, 1)"
            )),
            Line::req(format!(
                "xdg_toplevel@{}.move(wl_seat@{SEAT}, {s})",
                ids(win).toplevel
            )),
        ]
    }

    pub fn drag_end(&mut self, time_ms: u32) -> Vec<Line> {
        let s = self.next();
        vec![Line::ev(format!(
            "wl_pointer@{POINTER}.button({s}, {time_ms}, {BTN_LEFT}, 0)"
        ))]
    }

    /// Emitted when a released window stops moving.
    pub fn settled(win: usize, x: i32, y: i32, after_ms: u32) -> Vec<Line> {
        vec![
            Line::req(format!("wl_surface@{}.commit()", ids(win).surface)),
            Line::note(format!(
                "wl_surface@{} came to rest at {x},{y} after {after_ms} ms.",
                ids(win).surface
            )),
        ]
    }

    pub fn maximize(&mut self, win: usize, w: u32, h: u32) -> Vec<Line> {
        let t = ids(win);
        let s = self.next();
        vec![
            Line::req(format!("xdg_toplevel@{}.set_maximized()", t.toplevel)),
            Line::ev(format!(
                "xdg_toplevel@{}.configure({w}, {h}, [maximized, activated])",
                t.toplevel
            )),
            Line::ev(format!("xdg_surface@{}.configure({s})", t.xdg_surface)),
            Line::req(format!("xdg_surface@{}.ack_configure({s})", t.xdg_surface)),
            Line::req(format!("wl_surface@{}.commit()", t.surface)),
        ]
    }

    pub fn restore(&mut self, win: usize, w: u32, h: u32) -> Vec<Line> {
        let t = ids(win);
        let s = self.next();
        vec![
            Line::req(format!("xdg_toplevel@{}.unset_maximized()", t.toplevel)),
            Line::ev(format!(
                "xdg_toplevel@{}.configure({w}, {h}, [activated])",
                t.toplevel
            )),
            Line::ev(format!("xdg_surface@{}.configure({s})", t.xdg_surface)),
            Line::req(format!("xdg_surface@{}.ack_configure({s})", t.xdg_surface)),
            Line::req(format!("wl_surface@{}.commit()", t.surface)),
        ]
    }

    pub fn minimize(win: usize) -> Vec<Line> {
        vec![
            Line::req(format!(
                "xdg_toplevel@{}.set_minimized()",
                ids(win).toplevel
            )),
            Line::note("The window is parked in the dock and the client keeps running.".into()),
        ]
    }

    pub fn close(win: usize) -> Vec<Line> {
        let t = ids(win);
        vec![
            Line::ev(format!("xdg_toplevel@{}.close()", t.toplevel)),
            Line::req(format!("xdg_toplevel@{}.destroy()", t.toplevel)),
            Line::req(format!("xdg_surface@{}.destroy()", t.xdg_surface)),
            Line::req(format!("wl_surface@{}.destroy()", t.surface)),
        ]
    }

    pub fn reopen(&mut self, win: usize, was_closed: bool, w: u32, h: u32) -> Vec<Line> {
        let t = ids(win);
        let s = self.next();
        let mut out = Vec::with_capacity(6);
        if was_closed {
            out.push(Line::req(format!(
                "wl_compositor@{COMPOSITOR}.create_surface(new id wl_surface@{})",
                t.surface
            )));
            out.push(Line::req(format!(
                "xdg_wm_base@{WM_BASE}.get_xdg_surface(new id xdg_surface@{}, wl_surface@{})",
                t.xdg_surface, t.surface
            )));
            out.push(Line::req(format!(
                "xdg_surface@{}.get_toplevel(new id xdg_toplevel@{})",
                t.xdg_surface, t.toplevel
            )));
        }
        out.push(Line::ev(format!(
            "xdg_toplevel@{}.configure({w}, {h}, [activated])",
            t.toplevel
        )));
        out.push(Line::ev(format!(
            "xdg_surface@{}.configure({s})",
            t.xdg_surface
        )));
        out.push(Line::req(format!(
            "xdg_surface@{}.ack_configure({s})",
            t.xdg_surface
        )));
        out
    }

    pub fn key(&mut self, time_ms: u32, code: u32) -> Vec<Line> {
        let s = self.next();
        vec![
            Line::ev(format!("wl_keyboard@{KEYBOARD}.key({s}, {time_ms}, {code}, 1)")),
            Line::ev(format!("wl_keyboard@{KEYBOARD}.key({}, {time_ms}, {code}, 0)", s + 1)),
        ]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ids_do_not_collide() {
        let a = ids(0);
        let b = ids(1);
        assert_eq!(a.toplevel + 1, b.surface);
        assert!(a.surface > KEYBOARD);
    }

    #[test]
    fn requests_carry_the_arrow() {
        let mut w = Wire::default();
        let lines = w.drag_begin(1, 2213);
        assert_eq!(lines[0].dir, Dir::Event);
        assert_eq!(
            lines[1].render(2213.402),
            "2026-12-07 00:00:02 [WAYLAND] -> xdg_toplevel@25.move(wl_seat@7, 401)"
        );
        assert_eq!(
            lines[0].render(2213.402),
            "2026-12-07 00:00:02 [WAYLAND] wl_pointer@12.button(401, 2213, 272, 1)"
        );
    }

    #[test]
    fn serials_only_grow() {
        let mut w = Wire::default();
        w.focus(None, 0, 10, 10);
        w.focus(Some(0), 1, 10, 10);
        let last = w.drag_end(5);
        assert!(last[0].text.contains("button(404,"), "{}", last[0].text);
    }

    #[test]
    fn reopen_after_close_creates_objects_again() {
        let mut w = Wire::default();
        assert_eq!(w.reopen(2, true, 300, 200).len(), 6);
        assert_eq!(w.reopen(2, false, 300, 200).len(), 3);
        assert!(Wire::close(2)[0].text.starts_with("xdg_toplevel@28.close"));
    }

    #[test]
    fn arrows_map_to_evdev() {
        assert_eq!(arrow_code(-1, 0), 105);
        assert_eq!(arrow_code(1, 0), 106);
        assert_eq!(arrow_code(0, -1), 103);
        assert_eq!(arrow_code(0, 1), 108);
    }

    #[test]
    fn notes_use_compositor_component() {
        let line = Wire::boot().last().unwrap().render(1.0);
        assert!(line.contains("[COMPOSITOR]"), "{line}");
        assert!(line.starts_with("2026-12-07 "), "{line}");
    }

    #[test]
    fn events_use_wayland_component() {
        let line = Line::ev("wl_seat@7.capabilities(3)".into()).render(2213.402);
        assert_eq!(
            line,
            "2026-12-07 00:00:02 [WAYLAND] wl_seat@7.capabilities(3)"
        );
    }
}
