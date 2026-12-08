//! Boot and the animation frame.

use std::cell::RefCell;

use wasm_bindgen::prelude::*;
use wasm_bindgen::JsCast;
use web_sys::{HtmlCanvasElement, PointerEvent};

use crate::components::reveal::Reveal;
use crate::components::topbar::Topbar;
use crate::compositor::stage::Stage;
use crate::damage::Damage;
use crate::dom;
use crate::frame::FrameClock;
use crate::grove::{grove_ground, grove_ground_from_scroll};
use crate::input::{self, Input};
use crate::render::{Surface, Uniforms};
use crate::settings::{ShaderMode, Theme};
use crate::shaders::{Layer, MAX_WINDOWS};

const KEY_THEME: &str = "wawona.theme";

/// Backdrop drawing buffer scale. Half resolution, shown pixelated: the
/// dither cells stay crisp and the fragment count stays low.
const BACKDROP_SCALE: f32 = 0.5;
/// Longest delta fed to shader clocks, so a resumed tab does not jump.
const MAX_DT: f32 = 0.1;
/// Slot used for context loss on the backdrop canvas.
const SLOT_BACKDROP: usize = 0;
/// Damage keys for page sections start here; windows use their index.
const SURFACE_KEYS: u32 = 100;
/// How often slow-changing page facts are re-read, in ms.
const SLOW_EVERY_MS: f64 = 1000.0;

thread_local! {
    static APP: RefCell<Option<App>> = const { RefCell::new(None) };
    static RAF: RefCell<Option<Closure<dyn FnMut(f64)>>> = const { RefCell::new(None) };
}

struct Palette {
    canvas: [f32; 3],
    ink: [f32; 3],
    terra: [f32; 3],
    sage: [f32; 3],
    cyan: [f32; 3],
}

impl Palette {
    /// Read the design tokens from CSS so the shader and the page can never
    /// disagree. The literals are the dark theme, used only if a token is
    /// missing or not a six digit hex color.
    fn read() -> Palette {
        let get = |name: &str, fallback: [u8; 3]| {
            dom::css_color(name).unwrap_or(fallback.map(|c| f32::from(c) / 255.0))
        };
        Palette {
            canvas: get("--canvas", [0x01, 0x06, 0x10]),
            ink: get("--ink", [0xD9, 0xDF, 0xE5]),
            terra: get("--terracotta", [0xDE, 0x7B, 0x49]),
            sage: get("--sage", [0x6F, 0x8F, 0x9C]),
            cyan: get("--cyan", [0x50, 0xB4, 0xFF]),
        }
    }
}

struct App {
    clock: FrameClock,
    mode: ShaderMode,
    /// Continuous 0..=1 quality. Eases toward a FPS target; discrete
    /// `mode` follows with hysteresis so soft↔full can blend via amp.
    quality: f32,
    theme: Theme,
    reduced: bool,
    palette: Palette,
    backdrop: Option<Surface>,
    stage: Option<Stage>,
    topbar: Topbar,
    reveal: Reveal,
    damage: Damage,
    damage_live: bool,
    shader_time: f32,
    tick_acc: f32,
    dirty: bool,
    amp: f32,
    last_pointer: (f32, f32),
    doc_height: f32,
    slow_at: f64,
    ambient: bool,
    /// Bottom of the hero in page CSS px. Used to throttle the GPU once
    /// the visitor scrolls past the interactive stage.
    hero_bottom: f32,
}

/// Entry point, run by the wasm-bindgen glue when the module loads.
#[wasm_bindgen(start)]
pub fn boot() {
    std::panic::set_hook(Box::new(on_panic));
    // Prefer WebGPU when the browser has it (ADR-010). The CSS page stays
    // visible until the shared device (or WebGL2 fallback) is ready.
    wasm_bindgen_futures::spawn_local(async {
        let _ = crate::gpu::init().await;
        start_app();
    });
}

fn start_app() {
    let Some(window) = dom::window() else {
        return;
    };
    let now = window.performance().map_or(0.0, |p| p.now());
    let app = App::new(now);
    APP.with(|slot| {
        if let Ok(mut slot) = slot.try_borrow_mut() {
            *slot = Some(app);
        }
    });

    input::listen(&window, "pointermove", |e| {
        if let Some(p) = e.dyn_ref::<PointerEvent>() {
            input::set_pointer((p.client_x() as f32, p.client_y() as f32));
        }
    });
    // A lifted finger leaves no hover position behind.
    for name in ["pointerup", "pointercancel"] {
        input::listen(&window, name, |e| {
            if e.dyn_ref::<PointerEvent>().is_some_and(|p| p.pointer_type() == "touch") {
                input::set_pointer(input::OFFSCREEN);
            }
        });
    }
    if let Some(root) = dom::root() {
        input::listen(&root, "pointerleave", |_| input::set_pointer(input::OFFSCREEN));
    }
    input::listen(&window, "resize", |_| input::push(Input::Dirty));
    input::listen(&window, "scroll", |_| input::push(Input::Dirty));

    let frame = Closure::<dyn FnMut(f64)>::new(|now: f64| {
        if input::dead() {
            return;
        }
        APP.with(|slot| {
            if let Ok(mut slot) = slot.try_borrow_mut() {
                if let Some(app) = slot.as_mut() {
                    app.frame(now);
                }
            }
        });
        schedule();
    });
    RAF.with(|slot| {
        if let Ok(mut slot) = slot.try_borrow_mut() {
            *slot = Some(frame);
        }
    });
    schedule();
}

fn schedule() {
    RAF.with(|slot| {
        let Ok(slot) = slot.try_borrow() else {
            return;
        };
        if let (Some(cb), Some(window)) = (slot.as_ref(), dom::window()) {
            let _ = window.request_animation_frame(cb.as_ref().unchecked_ref());
        }
    });
}

/// A panic must never leave the page half interactive. Mark the module
/// dead, drop the classes that hide or restyle content for the live stage,
/// and the document is back to the HTML the generator wrote.
fn on_panic(info: &std::panic::PanicHookInfo<'_>) {
    input::kill();
    dom::log_error(&format!("wawona stage stopped: {info}"));
    for class in ["wasm-on", "reveal-on", "stage-gl"] {
        dom::set_root_class(class, false);
    }
}

impl App {
    fn new(now_ms: f64) -> App {
        let reduced = dom::reduced_motion();
        // Shader intensity is automatic. Ignore any leftover localStorage
        // from the old top-bar toggles.
        let mode = if reduced {
            ShaderMode::Off
        } else {
            ShaderMode::Full
        };
        let quality = if reduced { 0.0 } else { 1.0 };
        let theme = dom::stored(KEY_THEME)
            .and_then(|v| Theme::parse(&v))
            .unwrap_or(Theme::Auto);
        let resolved = theme.resolved(dom::prefers_light());
        dom::set_root_attr("data-shader", mode.as_str());
        // `data-theme` is the stored preference (including auto). CSS and the
        // FOUC script resolve auto from prefers-color-scheme.
        dom::set_root_attr("data-theme", theme.as_str());
        let _ = resolved;

        let backdrop = dom::query("canvas[data-backdrop]")
            .and_then(|c| c.dyn_into::<HtmlCanvasElement>().ok())
            .and_then(|c| Surface::new(c, Layer::Backdrop, SLOT_BACKDROP));
        let gl = backdrop.is_some();
        dom::set_root_class("stage-gl", gl);

        let stage = Stage::boot(gl, now_ms);
        let topbar = Topbar::boot(gl);
        topbar.set_theme(theme);

        let view_h = viewport()[1];
        let (reveal, reveal_on) = Reveal::boot(view_h);
        dom::set_root_class("reveal-on", reveal_on);
        dom::set_root_class("wasm-on", true);

        let ambient = dom::document()
            .and_then(|d| d.body())
            .is_some_and(|b| b.get_attribute("data-stage").as_deref() == Some("ambient"));

        App {
            clock: FrameClock::default(),
            mode,
            quality,
            theme,
            reduced,
            palette: Palette::read(),
            backdrop,
            stage,
            topbar,
            reveal,
            damage: Damage::default(),
            damage_live: false,
            shader_time: 0.0,
            tick_acc: 0.0,
            dirty: true,
            amp: if ambient { 0.35 } else { 1.0 },
            last_pointer: input::OFFSCREEN,
            doc_height: dom::doc_height(),
            slow_at: now_ms,
            ambient,
            hero_bottom: 0.0,
        }
    }

    fn frame(&mut self, now: f64) {
        let dt = self.clock.tick(now);
        let shader_dt = dt.min(MAX_DT);
        self.auto_quality(shader_dt);

        for event in input::drain() {
            self.handle(event, now);
        }
        if now - self.slow_at > SLOW_EVERY_MS {
            self.slow_at = now;
            let reduced = dom::reduced_motion();
            let height = dom::doc_height();
            if reduced != self.reduced || (height - self.doc_height).abs() > 0.5 {
                self.reduced = reduced;
                self.doc_height = height;
                self.dirty = true;
            }
        }
        let pointer = input::pointer();
        if pointer != self.last_pointer {
            self.last_pointer = pointer;
            self.dirty = true;
        }

        let scroll = dom::scroll_y();
        self.refresh_hero_amp(scroll);
        if let Some(stage) = self.stage.as_mut() {
            let report = stage.frame(dt, now, self.reduced);
            for (key, r) in report.damage {
                self.damage.mark(key, [r[0], r[1] + scroll, r[2], r[3]]);
            }
        }
        let was_live = self.damage_live;
        self.damage_live = self.damage.step(shader_dt);
        let damage_redraw = self.mode == ShaderMode::Damage && (self.damage_live || was_live);

        // The backdrop moves slowly, so it is redrawn on a fixed cadence
        // below the display rate instead of every frame. Past the hero the
        // cadence drops further so long docs stay cheap.
        let animate = !self.reduced && self.mode.draws() && self.amp > 0.05;
        let mut tick = false;
        if animate {
            self.tick_acc += shader_dt;
            let every = if self.amp < 0.45 {
                1.0 / 8.0
            } else if self.mode == ShaderMode::Soft {
                1.0 / 10.0
            } else {
                1.0 / 30.0
            };
            if self.tick_acc >= every {
                self.shader_time += self.tick_acc;
                self.tick_acc = 0.0;
                tick = true;
            }
        }

        if self.mode.draws() {
            let redraw = tick || self.dirty || damage_redraw;
            let uniforms = self.uniforms(scroll, pointer);
            if redraw {
                if let Some(backdrop) = self.backdrop.as_mut() {
                    let canvas = backdrop.canvas();
                    let (w, h) = (canvas.client_width() as f32, canvas.client_height() as f32);
                    if w >= 1.0 && h >= 1.0 {
                        backdrop.fit(w, h, BACKDROP_SCALE);
                        backdrop.draw(&uniforms, [0.0, 0.0]);
                    }
                }
            }
            if let Some(stage) = self.stage.as_mut() {
                stage.draw_glass(&uniforms, redraw);
                stage.draw_demo(&uniforms, shader_dt, now, self.clock.fps(), animate);
            }
        } else if self.stage.is_some() {
            // Shaders are off, but the demo window is a client: it keeps
            // one still frame.
            let uniforms = self.uniforms(scroll, pointer);
            let fps = self.clock.fps();
            if let Some(stage) = self.stage.as_mut() {
                stage.draw_demo(&uniforms, shader_dt, now, fps, false);
            }
        }

        self.topbar.tick(now, &self.clock);
        self.reveal.tick(now, &self.clock, viewport()[1]);
        self.dirty = false;
    }

    fn handle(&mut self, event: Input, now: f64) {
        match event {
            // Mode buttons are retired. Quality tracks FPS in `auto_quality`.
            Input::Mode(_) => {}
            Input::Theme => {
                self.theme = self.theme.toggled();
                dom::set_root_attr("data-theme", self.theme.as_str());
                dom::store(KEY_THEME, self.theme.as_str());
                self.topbar.set_theme(self.theme);
                self.palette = Palette::read();
                self.invalidate();
            }
            Input::Mapped { idx } => {
                if let Some(r) = self.reveal.map(idx) {
                    let key = SURFACE_KEYS + idx as u32;
                    self.damage.mark(key, [r[0], r[1] + dom::scroll_y(), r[2], r[3]]);
                    self.dirty = true;
                }
            }
            Input::Dirty => {
                self.doc_height = dom::doc_height();
                self.dirty = true;
            }
            Input::GlLost(SLOT_BACKDROP) => {
                if let Some(b) = self.backdrop.as_mut() {
                    b.on_lost();
                }
            }
            Input::GlRestored(SLOT_BACKDROP) => {
                if let Some(b) = self.backdrop.as_mut() {
                    b.on_restored();
                }
                self.dirty = true;
            }
            Input::GlLost(slot) => {
                if let Some(stage) = self.stage.as_mut() {
                    stage.gl_lost(slot);
                }
            }
            Input::GlRestored(slot) => {
                if let Some(stage) = self.stage.as_mut() {
                    stage.gl_restored(slot);
                }
            }
            other => {
                if let Some(stage) = self.stage.as_mut() {
                    stage.handle(other, now, self.reduced);
                }
            }
        }
    }

    fn invalidate(&mut self) {
        self.dirty = true;
        if let Some(stage) = self.stage.as_mut() {
            stage.invalidate();
        }
    }

    /// Pick shader intensity from frame time. Ease quality so Soft↔Full
    /// (and Off) can live-switch without a hard cut. Pointer on the page
    /// boosts toward Full so trees and glow react on hover.
    fn auto_quality(&mut self, dt: f32) {
        if self.reduced {
            if self.mode != ShaderMode::Off || self.quality > 0.0 {
                self.quality = 0.0;
                self.apply_mode(ShaderMode::Off);
            }
            return;
        }
        let hovering = input::pointer() != input::OFFSCREEN;
        let fps = self.clock.fps() as f32;
        // Warm-up: clock has no samples yet.
        let mut target = if fps <= 0.0 {
            self.quality
        } else if fps < 28.0 {
            0.0
        } else if fps < 48.0 {
            0.45
        } else {
            1.0
        };
        // Hover pulls quality up so Full still feels intentional even when
        // auto softens for FPS. Leave room to drop if the frame budget dies.
        if hovering {
            target = target.max(0.92);
        }
        // About half a second to cross the full range; hover snaps faster.
        let rate = if hovering { 4.5 } else { 2.0 };
        let step = (target - self.quality).clamp(-rate * dt, rate * dt);
        if step.abs() > 0.0001 {
            self.quality = (self.quality + step).clamp(0.0, 1.0);
            self.dirty = true;
        }
        let next = if self.quality < 0.18 {
            ShaderMode::Off
        } else if self.quality < 0.68 {
            ShaderMode::Soft
        } else {
            ShaderMode::Full
        };
        if next != self.mode {
            self.apply_mode(next);
        }
    }

    fn apply_mode(&mut self, mode: ShaderMode) {
        self.mode = mode;
        dom::set_root_attr("data-shader", mode.as_str());
        self.invalidate();
    }

    fn uniforms(&self, scroll: f32, pointer: (f32, f32)) -> Uniforms {
        let (dmg, dmg_age) = self.damage.uniforms(scroll);
        let light = match self.theme.resolved(dom::prefers_light()) {
            Theme::Light => 1.0,
            _ => 0.0,
        };
        // Soften amp while quality is mid-transition so Soft↔Full eases.
        // Hover bumps amp so trees and light react under the pointer.
        let hover_boost = if input::pointer() != input::OFFSCREEN {
            1.18
        } else {
            1.0
        };
        let q_amp = if self.mode == ShaderMode::Off {
            0.0
        } else {
            (0.55 + 0.45 * self.quality) * hover_boost
        };
        let view = viewport();
        Uniforms {
            view,
            time: self.shader_time,
            scroll,
            pointer: [pointer.0, pointer.1],
            mode: self.mode.uniform(),
            amp: self.amp * q_amp,
            light,
            canvas: self.palette.canvas,
            ink: self.palette.ink,
            terra: self.palette.terra,
            sage: self.palette.sage,
            cyan: self.palette.cyan,
            win: [0.0; MAX_WINDOWS * 4],
            meta: [0.0; MAX_WINDOWS * 4],
            count: 0,
            dmg,
            dmg_age,
            ground: grove_marker_ground(self.doc_height, scroll, view[1]),
        }
    }

    /// Hero-only heavy effects: full amp while the stage is on screen,
    /// soft fade after scroll past the hero, quieter still on ambient pages.
    fn refresh_hero_amp(&mut self, scroll: f32) {
        if self.ambient {
            self.amp = 0.35;
            return;
        }
        if self.hero_bottom <= 1.0 {
            if let Some(hero) = dom::query(".hero") {
                let r = dom::rect(&hero);
                self.hero_bottom = scroll + r[1] + r[3];
            } else if let Some(stage) = dom::query("[data-stage-root]") {
                let r = dom::rect(&stage);
                self.hero_bottom = scroll + r[1] + r[3];
            } else {
                self.hero_bottom = viewport()[1];
            }
        }
        let past = (scroll - self.hero_bottom * 0.55).max(0.0);
        // Keep enough amp at the page end that the sequoia stand reads as
        // silhouettes, not a blank CSS grid behind the footer.
        let fade = (1.0 - past / (viewport()[1].max(320.0) * 0.85)).clamp(0.4, 1.0);
        let next = fade;
        if (next - self.amp).abs() > 0.02 {
            self.amp = next;
            self.dirty = true;
        }
    }
}

/// Viewport size in CSS px. Prefer `innerHeight` so mobile URL-bar chrome
/// matches what the visitor actually sees (clientHeight can be taller).
fn viewport() -> [f32; 2] {
    if let Some(w) = dom::window() {
        let iw = w.inner_width().ok().and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
        let ih = w.inner_height().ok().and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
        if iw > 0.0 && ih > 0.0 {
            return [iw, ih];
        }
    }
    dom::root().map_or([0.0, 0.0], |r| [r.client_width() as f32, r.client_height() as f32])
}

/// Grove Y from `.foot-grove` when present; scroll metrics otherwise.
fn grove_marker_ground(doc_height: f32, scroll: f32, view_h: f32) -> f32 {
    let from_scroll = grove_ground_from_scroll(doc_height, scroll, view_h);
    if let Some(marker) = dom::query(".foot-grove") {
        let r = dom::rect(&marker);
        let from_marker = grove_ground(r[1], r[1] + r[3], view_h);
        // Prefer the marker. Fall back only if it is wildly below the scroll
        // baseline (missing layout). Never take min(): that pulled the stand
        // on-screen early and fought the vertical rise.
        if from_marker <= from_scroll + view_h {
            return from_marker;
        }
    }
    from_scroll
}
