//! Input queue.
//!
//! Browser event handlers are the only re-entrant code on the page. They do
//! one thing: push an [`Input`]. The animation frame drains the queue and
//! is the single place that mutates state, so a handler can never observe a
//! half-updated compositor or hit a `RefCell` that is already borrowed.

use std::cell::{Cell, RefCell};

use wasm_bindgen::prelude::*;
use wasm_bindgen::JsCast;
use web_sys::{Event, EventTarget};

use crate::settings::ShaderMode;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Action {
    Minimize,
    Maximize,
    Close,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Input {
    /// Pointer went down on a window. `drag` when it was on the title bar.
    Down { win: usize, x: f32, y: f32, drag: bool },
    /// Pointer released or lost.
    Up { cancel: bool },
    /// A window control was pressed.
    Act { win: usize, act: Action },
    /// A dock entry was pressed: bring the window back.
    Dock { win: usize },
    /// Arrow key on a focused window.
    Key { win: usize, dx: i32, dy: i32 },
    /// Keyboard focus moved into a window.
    FocusIn { win: usize },
    Mode(ShaderMode),
    Theme,
    /// A page section entered the viewport for the first time.
    Mapped { idx: usize },
    StageVisible(bool),
    /// Scroll or resize: canvases need a redraw.
    Dirty,
    /// Machines list: Start/Stop or Focus for a row.
    Machine { idx: usize, act: MachineAct },
    GlLost(usize),
    GlRestored(usize),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MachineAct {
    Toggle,
    Focus,
}

thread_local! {
    static QUEUE: RefCell<Vec<Input>> = const { RefCell::new(Vec::new()) };
    static POINTER: Cell<(f32, f32)> = const { Cell::new(OFFSCREEN) };
    static DEAD: Cell<bool> = const { Cell::new(false) };
}

/// Pointer position used before the first move and after it leaves.
pub const OFFSCREEN: (f32, f32) = (-9999.0, -9999.0);

/// Upper bound on queued inputs. A stalled frame loop must not grow memory.
const MAX_QUEUE: usize = 256;

pub fn push(input: Input) {
    QUEUE.with(|q| {
        if let Ok(mut q) = q.try_borrow_mut() {
            if q.len() < MAX_QUEUE {
                q.push(input);
            }
        }
    });
}

pub fn drain() -> Vec<Input> {
    QUEUE.with(|q| q.try_borrow_mut().map(|mut q| std::mem::take(&mut *q)).unwrap_or_default())
}

pub fn pointer() -> (f32, f32) {
    POINTER.with(Cell::get)
}

pub fn set_pointer(p: (f32, f32)) {
    POINTER.with(|c| c.set(p));
}

/// Set once by the panic hook. Every handler and the frame loop check it.
pub fn dead() -> bool {
    DEAD.with(Cell::get)
}

pub fn kill() {
    DEAD.with(|d| d.set(true));
}

/// Attach a listener for the life of the page.
pub fn listen(target: &EventTarget, name: &str, mut f: impl FnMut(Event) + 'static) {
    let cb = Closure::<dyn FnMut(Event)>::new(move |e: Event| {
        if !dead() {
            f(e);
        }
    });
    let _ = target.add_event_listener_with_callback(name, cb.as_ref().unchecked_ref());
    cb.forget();
}
