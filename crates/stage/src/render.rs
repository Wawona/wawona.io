//! GPU surface for the stage.
//!
//! Prefers WebGPU + WGSL (`stage.wgsl`, ADR-010) when `navigator.gpu` is
//! available and [`crate::gpu::init`] succeeded. Falls back to WebGL2 +
//! GLSL ES 3.00 (`stage.frag`) otherwise.

use wasm_bindgen::{JsCast, JsValue};
use web_sys::{
    HtmlCanvasElement, WebGl2RenderingContext as Gl, WebGlProgram, WebGlShader,
    WebGlUniformLocation,
};

use crate::dom;
use crate::gpu::{self, GpuSurface};
use crate::input::{self, Input};
use crate::shaders::{Layer, FRAG, MAX_DAMAGE, MAX_WINDOWS, U, UNIFORM_NAMES, VERT};

/// Largest drawing buffer edge. Guards against absurd sizes on huge
/// displays and against the driver limit on older phones.
const MAX_EDGE: f32 = 4096.0;

/// Everything the shader reads, in CSS pixels and 0..1 colors.
#[derive(Clone, Debug)]
pub struct Uniforms {
    pub view: [f32; 2],
    pub time: f32,
    pub scroll: f32,
    pub pointer: [f32; 2],
    pub mode: i32,
    pub amp: f32,
    pub light: f32,
    pub canvas: [f32; 3],
    pub ink: [f32; 3],
    pub terra: [f32; 3],
    pub sage: [f32; 3],
    pub cyan: [f32; 3],
    pub win: [f32; MAX_WINDOWS * 4],
    pub meta: [f32; MAX_WINDOWS * 4],
    pub count: i32,
    pub dmg: [f32; MAX_DAMAGE * 4],
    pub dmg_age: [f32; MAX_DAMAGE],
    pub ground: f32,
}

pub enum Surface {
    WebGpu(GpuSurface),
    WebGl2(GlSurface),
}

pub struct GlSurface {
    canvas: HtmlCanvasElement,
    gl: Gl,
    prog: Option<WebGlProgram>,
    locs: Vec<Option<WebGlUniformLocation>>,
    layer: Layer,
    lost: bool,
    px: f32,
}

impl Surface {
    /// Prefer a ready WebGPU shared device. Else WebGL2. `None` when both fail.
    pub fn new(canvas: HtmlCanvasElement, layer: Layer, slot: usize) -> Option<Surface> {
        if let Some(shared) = gpu::shared() {
            if let Some(s) = GpuSurface::new(canvas.clone(), layer, shared) {
                return Some(Surface::WebGpu(s));
            }
        }
        GlSurface::new(canvas, layer, slot).map(Surface::WebGl2)
    }

    pub fn canvas(&self) -> &HtmlCanvasElement {
        match self {
            Surface::WebGpu(s) => s.canvas(),
            Surface::WebGl2(s) => s.canvas(),
        }
    }

    pub fn fit(&mut self, css_w: f32, css_h: f32, scale: f32) -> bool {
        match self {
            Surface::WebGpu(s) => s.fit(css_w, css_h, scale),
            Surface::WebGl2(s) => s.fit(css_w, css_h, scale),
        }
    }

    pub fn draw(&self, u: &Uniforms, origin: [f32; 2]) {
        match self {
            Surface::WebGpu(s) => s.draw(u, origin),
            Surface::WebGl2(s) => s.draw(u, origin),
        }
    }

    pub fn on_lost(&mut self) {
        if let Surface::WebGl2(s) = self {
            s.on_lost();
        }
    }

    pub fn on_restored(&mut self) {
        if let Surface::WebGl2(s) = self {
            s.on_restored();
        }
    }
}

impl GlSurface {
    /// `None` when WebGL2 is unavailable or the program fails to link. The
    /// page then keeps its CSS backdrop.
    pub fn new(canvas: HtmlCanvasElement, layer: Layer, slot: usize) -> Option<GlSurface> {
        let opts = js_sys::Object::new();
        for (key, value) in [
            ("alpha", JsValue::TRUE),
            ("antialias", JsValue::FALSE),
            ("depth", JsValue::FALSE),
            ("stencil", JsValue::FALSE),
            ("premultipliedAlpha", JsValue::TRUE),
            ("preserveDrawingBuffer", JsValue::FALSE),
            ("powerPreference", JsValue::from_str("low-power")),
        ] {
            let _ = js_sys::Reflect::set(&opts, &JsValue::from_str(key), &value);
        }
        let gl = canvas
            .get_context_with_context_options("webgl2", &opts)
            .ok()
            .flatten()?
            .dyn_into::<Gl>()
            .ok()?;

        input::listen(&canvas, "webglcontextlost", move |e| {
            // Without preventDefault the browser never restores the context.
            e.prevent_default();
            input::push(Input::GlLost(slot));
        });
        input::listen(&canvas, "webglcontextrestored", move |_| {
            input::push(Input::GlRestored(slot));
        });

        let mut s = GlSurface {
            canvas,
            gl,
            prog: None,
            locs: Vec::new(),
            layer,
            lost: false,
            px: 1.0,
        };
        s.build().then_some(s)
    }

    fn build(&mut self) -> bool {
        let gl = &self.gl;
        let Some(prog) = link(gl) else {
            self.prog = None;
            return false;
        };
        self.locs = UNIFORM_NAMES
            .iter()
            .map(|name| gl.get_uniform_location(&prog, name))
            .collect();
        gl.use_program(Some(&prog));
        gl.disable(Gl::BLEND);
        gl.disable(Gl::DEPTH_TEST);
        self.prog = Some(prog);
        true
    }

    pub fn on_lost(&mut self) {
        self.lost = true;
        self.prog = None;
    }

    pub fn on_restored(&mut self) {
        self.lost = !self.build();
    }

    pub fn canvas(&self) -> &HtmlCanvasElement {
        &self.canvas
    }

    /// Match the drawing buffer to a CSS size. Returns true when it changed.
    pub fn fit(&mut self, css_w: f32, css_h: f32, scale: f32) -> bool {
        self.px = scale;
        let w = (css_w * scale).round().clamp(1.0, MAX_EDGE) as u32;
        let h = (css_h * scale).round().clamp(1.0, MAX_EDGE) as u32;
        if self.canvas.width() == w && self.canvas.height() == h {
            return false;
        }
        self.canvas.set_width(w);
        self.canvas.set_height(h);
        true
    }

    /// Draw one frame. `origin` is the canvas top left in viewport CSS px.
    pub fn draw(&self, u: &Uniforms, origin: [f32; 2]) {
        if self.lost || self.gl.is_context_lost() {
            return;
        }
        let (Some(prog), gl) = (self.prog.as_ref(), &self.gl) else {
            return;
        };
        let (w, h) = (self.canvas.width(), self.canvas.height());
        gl.viewport(0, 0, w as i32, h as i32);
        gl.use_program(Some(prog));

        let l = |slot: U| self.locs.get(slot as usize).and_then(Option::as_ref);
        gl.uniform2f(l(U::Res), w as f32, h as f32);
        gl.uniform1f(l(U::Px), self.px);
        gl.uniform2f(l(U::Origin), origin[0], origin[1]);
        gl.uniform2f(l(U::View), u.view[0], u.view[1]);
        gl.uniform1f(l(U::Time), u.time);
        gl.uniform1f(l(U::Scroll), u.scroll);
        gl.uniform2f(l(U::Pointer), u.pointer[0], u.pointer[1]);
        gl.uniform1i(l(U::Layer), self.layer as i32);
        gl.uniform1i(l(U::Mode), u.mode);
        gl.uniform1f(l(U::Amp), u.amp);
        gl.uniform1f(l(U::Light), u.light);
        gl.uniform3fv_with_f32_array(l(U::Canvas), &u.canvas);
        gl.uniform3fv_with_f32_array(l(U::Ink), &u.ink);
        gl.uniform3fv_with_f32_array(l(U::Terra), &u.terra);
        gl.uniform3fv_with_f32_array(l(U::Sage), &u.sage);
        gl.uniform3fv_with_f32_array(l(U::Cyan), &u.cyan);
        gl.uniform4fv_with_f32_array(l(U::Win), &u.win);
        gl.uniform4fv_with_f32_array(l(U::Meta), &u.meta);
        gl.uniform1i(l(U::Count), u.count);
        gl.uniform4fv_with_f32_array(l(U::Dmg), &u.dmg);
        gl.uniform1fv_with_f32_array(l(U::DmgAge), &u.dmg_age);
        gl.uniform1f(l(U::Ground), u.ground);

        gl.draw_arrays(Gl::TRIANGLES, 0, 3);
    }
}

fn link(gl: &Gl) -> Option<WebGlProgram> {
    let vs = compile(gl, Gl::VERTEX_SHADER, VERT)?;
    let fs = compile(gl, Gl::FRAGMENT_SHADER, FRAG)?;
    let prog = gl.create_program()?;
    gl.attach_shader(&prog, &vs);
    gl.attach_shader(&prog, &fs);
    gl.link_program(&prog);
    // The program keeps what it needs; the shader objects can go.
    gl.delete_shader(Some(&vs));
    gl.delete_shader(Some(&fs));
    let ok = gl
        .get_program_parameter(&prog, Gl::LINK_STATUS)
        .as_bool()
        .unwrap_or(false);
    if !ok {
        if !gl.is_context_lost() {
            dom::log_error(&format!(
                "wawona stage: program link failed: {}",
                gl.get_program_info_log(&prog).unwrap_or_default()
            ));
        }
        gl.delete_program(Some(&prog));
        return None;
    }
    Some(prog)
}

fn compile(gl: &Gl, kind: u32, src: &str) -> Option<WebGlShader> {
    let shader = gl.create_shader(kind)?;
    gl.shader_source(&shader, src);
    gl.compile_shader(&shader);
    let ok = gl
        .get_shader_parameter(&shader, Gl::COMPILE_STATUS)
        .as_bool()
        .unwrap_or(false);
    if !ok {
        if !gl.is_context_lost() {
            dom::log_error(&format!(
                "wawona stage: shader compile failed: {}",
                gl.get_shader_info_log(&shader).unwrap_or_default()
            ));
        }
        gl.delete_shader(Some(&shader));
        return None;
    }
    Some(shader)
}
