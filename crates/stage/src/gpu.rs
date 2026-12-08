//! Shared WebGPU device for the stage (ADR-010).
//!
//! Boot awaits [`init`]. Surfaces then prefer WebGPU when the shared
//! device exists; otherwise they stay on WebGL2.

use std::cell::RefCell;
use std::rc::Rc;

use wasm_bindgen::JsCast;
use wasm_bindgen_futures::JsFuture;
use web_sys::{
    gpu_buffer_usage, gpu_texture_usage, Gpu, GpuAutoLayoutMode, GpuBindGroup,
    GpuBindGroupDescriptor, GpuBindGroupEntry, GpuBuffer, GpuBufferBinding, GpuBufferDescriptor,
    GpuCanvasAlphaMode, GpuCanvasConfiguration, GpuCanvasContext, GpuColorTargetState, GpuDevice,
    GpuFragmentState, GpuLoadOp, GpuPrimitiveState, GpuPrimitiveTopology, GpuQueue,
    GpuRenderPassColorAttachment, GpuRenderPassDescriptor, GpuRenderPipeline,
    GpuRenderPipelineDescriptor, GpuShaderModuleDescriptor, GpuStoreOp, GpuTextureFormat,
    GpuVertexState, HtmlCanvasElement, Navigator,
};

use crate::dom;
use crate::render::Uniforms;
use crate::shaders::{Layer, WGSL, MAX_DAMAGE, MAX_WINDOWS};

const UBO_BYTES: u32 = 160;
const WIN_BYTES: u32 = (MAX_WINDOWS * 16) as u32;
const META_BYTES: u32 = (MAX_WINDOWS * 16) as u32;
const DMG_BYTES: u32 = (MAX_DAMAGE * 16) as u32;
const AGE_BYTES: u32 = 16;

thread_local! {
    static SHARED: RefCell<Option<Rc<SharedGpu>>> = const { RefCell::new(None) };
}

/// Device + pipeline shared by every WebGPU canvas.
pub struct SharedGpu {
    pub device: GpuDevice,
    pub queue: GpuQueue,
    pub pipeline: GpuRenderPipeline,
    pub format: GpuTextureFormat,
}

/// One canvas configured for WebGPU.
pub struct GpuSurface {
    canvas: HtmlCanvasElement,
    ctx: GpuCanvasContext,
    shared: Rc<SharedGpu>,
    layer: Layer,
    ubo: GpuBuffer,
    win: GpuBuffer,
    meta: GpuBuffer,
    dmg: GpuBuffer,
    age: GpuBuffer,
    bind: GpuBindGroup,
    px: f32,
    configured: bool,
}

/// Load the shared device. Idempotent. Returns whether WebGPU is ready.
pub async fn init() -> bool {
    if SHARED.with(|s| s.borrow().is_some()) {
        return true;
    }
    match build_shared().await {
        Some(shared) => {
            SHARED.with(|s| *s.borrow_mut() = Some(Rc::new(shared)));
            true
        }
        None => false,
    }
}

pub fn shared() -> Option<Rc<SharedGpu>> {
    SHARED.with(|s| s.borrow().clone())
}

impl GpuSurface {
    pub fn new(canvas: HtmlCanvasElement, layer: Layer, shared: Rc<SharedGpu>) -> Option<Self> {
        let ctx = canvas
            .get_context("webgpu")
            .ok()
            .flatten()?
            .dyn_into::<GpuCanvasContext>()
            .ok()?;

        let mk = |size: u32| -> Option<GpuBuffer> {
            let desc = GpuBufferDescriptor::new(
                size,
                gpu_buffer_usage::UNIFORM | gpu_buffer_usage::COPY_DST,
            );
            shared.device.create_buffer(&desc).ok()
        };
        let ubo = mk(UBO_BYTES)?;
        let win = mk(WIN_BYTES)?;
        let meta = mk(META_BYTES)?;
        let dmg = mk(DMG_BYTES)?;
        let age = mk(AGE_BYTES)?;

        let layout = shared.pipeline.get_bind_group_layout(0);
        let bindings: Vec<_> = [&ubo, &win, &meta, &dmg, &age]
            .into_iter()
            .enumerate()
            .map(|(i, buf)| {
                let binding = GpuBufferBinding::new(buf);
                GpuBindGroupEntry::new_with_gpu_buffer_binding(i as u32, &binding)
            })
            .collect();
        let bg_desc = GpuBindGroupDescriptor::new(&bindings, &layout);
        let bind = shared.device.create_bind_group(&bg_desc);

        Some(Self {
            canvas,
            ctx,
            shared,
            layer,
            ubo,
            win,
            meta,
            dmg,
            age,
            bind,
            px: 1.0,
            configured: false,
        })
    }

    pub fn canvas(&self) -> &HtmlCanvasElement {
        &self.canvas
    }

    pub fn fit(&mut self, css_w: f32, css_h: f32, scale: f32) -> bool {
        self.px = scale;
        let w = (css_w * scale).round().clamp(1.0, 4096.0) as u32;
        let h = (css_h * scale).round().clamp(1.0, 4096.0) as u32;
        if self.canvas.width() == w && self.canvas.height() == h && self.configured {
            return false;
        }
        self.canvas.set_width(w);
        self.canvas.set_height(h);
        let cfg = GpuCanvasConfiguration::new(&self.shared.device, self.shared.format);
        cfg.set_alpha_mode(GpuCanvasAlphaMode::Premultiplied);
        cfg.set_usage(gpu_texture_usage::RENDER_ATTACHMENT);
        if let Err(err) = self.ctx.configure(&cfg) {
            dom::log_error(&format!("wawona stage: webgpu configure failed: {err:?}"));
            return false;
        }
        self.configured = true;
        true
    }

    pub fn draw(&self, u: &Uniforms, origin: [f32; 2]) {
        if !self.configured {
            return;
        }
        let Ok(texture) = self.ctx.get_current_texture() else {
            return;
        };
        let Ok(view) = texture.create_view() else {
            return;
        };
        let (w, h) = (self.canvas.width() as f32, self.canvas.height() as f32);

        let ubo = pack_ubo(u, self.layer, origin, self.px, w, h);
        write_buf(&self.shared.queue, &self.ubo, &ubo);
        write_buf(
            &self.shared.queue,
            &self.win,
            &as_bytes_f32(&u.win[..MAX_WINDOWS * 4]),
        );
        write_buf(
            &self.shared.queue,
            &self.meta,
            &as_bytes_f32(&u.meta[..MAX_WINDOWS * 4]),
        );
        write_buf(
            &self.shared.queue,
            &self.dmg,
            &as_bytes_f32(&u.dmg[..MAX_DAMAGE * 4]),
        );
        let mut ages = [0.0f32; 4];
        ages[..MAX_DAMAGE.min(4)].copy_from_slice(&u.dmg_age[..MAX_DAMAGE.min(4)]);
        write_buf(&self.shared.queue, &self.age, &as_bytes_f32(&ages));

        let color = GpuRenderPassColorAttachment::new_with_gpu_texture_view(
            GpuLoadOp::Clear,
            GpuStoreOp::Store,
            &view,
        );
        // Clear to transparent so CSS backdrop shows through soft/off modes.
        let zero = js_sys::Number::from(0.0);
        color.set_clear_value(&[zero.clone(), zero.clone(), zero.clone(), zero]);

        let colors = [js_sys::JsNullable::wrap(color)];
        let pass_desc = GpuRenderPassDescriptor::new(&colors);
        let encoder = self.shared.device.create_command_encoder();
        let Ok(pass) = encoder.begin_render_pass(&pass_desc) else {
            return;
        };
        pass.set_pipeline(&self.shared.pipeline);
        pass.set_bind_group(0, Some(&self.bind));
        pass.draw(3);
        pass.end();
        let cmd = encoder.finish();
        self.shared.queue.submit(&[cmd]);
    }
}

fn navigator_gpu() -> Option<Gpu> {
    let window = dom::window()?;
    let nav: Navigator = window.navigator();
    // `navigator.gpu` is undefined when WebGPU is off.
    let gpu = js_sys::Reflect::get(&nav, &"gpu".into()).ok()?;
    if gpu.is_undefined() || gpu.is_null() {
        return None;
    }
    gpu.dyn_into::<Gpu>().ok()
}

async fn build_shared() -> Option<SharedGpu> {
    let gpu = navigator_gpu()?;
    let format = gpu.get_preferred_canvas_format();
    let adapter_p = gpu.request_adapter();
    let adapter_v = JsFuture::from(adapter_p).await.ok()?;
    if adapter_v.is_null() || adapter_v.is_undefined() {
        return None;
    }
    let adapter: web_sys::GpuAdapter = adapter_v.dyn_into().ok()?;
    let device_p = adapter.request_device();
    let device_v = JsFuture::from(device_p).await.ok()?;
    let device: GpuDevice = device_v.dyn_into().ok()?;
    let queue = device.queue();

    let module = device.create_shader_module(&GpuShaderModuleDescriptor::new(WGSL));
    // createRenderPipeline can succeed while the module still has WGSL
    // errors; those only show up as a blank canvas. Fail closed to WebGL2.
    let info_p = module.get_compilation_info();
    if let Ok(info_v) = JsFuture::from(info_p).await {
        if let Ok(info) = info_v.dyn_into::<web_sys::GpuCompilationInfo>() {
            let msgs = info.messages();
            for i in 0..msgs.length() {
                let msg = msgs.get(i);
                if msg.type_() == web_sys::GpuCompilationMessageType::Error {
                    dom::log_error(&format!(
                        "wawona stage: wgsl {}:{} {}",
                        msg.line_num(),
                        msg.line_pos(),
                        msg.message()
                    ));
                    return None;
                }
            }
        }
    }

    let vertex = GpuVertexState::new(&module);
    vertex.set_entry_point("vs_main");
    let target = GpuColorTargetState::new(format);
    let targets = [js_sys::JsNullable::wrap(target)];
    let fragment = GpuFragmentState::new(&module, &targets);
    fragment.set_entry_point("fs_main");
    let primitive = GpuPrimitiveState::new();
    primitive.set_topology(GpuPrimitiveTopology::TriangleList);

    let desc =
        GpuRenderPipelineDescriptor::new_with_gpu_auto_layout_mode(GpuAutoLayoutMode::Auto, &vertex);
    desc.set_fragment(&fragment);
    desc.set_primitive(&primitive);

    let pipeline = match device.create_render_pipeline(&desc) {
        Ok(p) => p,
        Err(err) => {
            dom::log_error(&format!("wawona stage: webgpu pipeline failed: {err:?}"));
            return None;
        }
    };

    Some(SharedGpu {
        device,
        queue,
        pipeline,
        format,
    })
}

fn write_buf(queue: &GpuQueue, buf: &GpuBuffer, bytes: &[u8]) {
    let _ = queue.write_buffer_with_u32_and_u8_slice(buf, 0, bytes);
}

fn as_bytes_f32(v: &[f32]) -> Vec<u8> {
    let mut out = Vec::with_capacity(v.len() * 4);
    for f in v {
        out.extend_from_slice(&f.to_le_bytes());
    }
    out
}

fn pack_ubo(u: &Uniforms, layer: Layer, origin: [f32; 2], px: f32, w: f32, h: f32) -> Vec<u8> {
    let mut b = Vec::with_capacity(UBO_BYTES as usize);
    let push_f = |b: &mut Vec<u8>, v: f32| b.extend_from_slice(&v.to_le_bytes());
    let push_i = |b: &mut Vec<u8>, v: i32| b.extend_from_slice(&v.to_le_bytes());
    let push3 = |b: &mut Vec<u8>, v: [f32; 3]| {
        push_f(b, v[0]);
        push_f(b, v[1]);
        push_f(b, v[2]);
        push_f(b, 0.0);
    };

    push_f(&mut b, w);
    push_f(&mut b, h);
    push_f(&mut b, px);
    // Byte 12: matches WGSL `ground` (see stage.wgsl). Keep this early so a
    // tail-alignment quirk cannot drop the sequoia baseline.
    push_f(&mut b, u.ground);

    push_f(&mut b, origin[0]);
    push_f(&mut b, origin[1]);
    push_f(&mut b, u.view[0]);
    push_f(&mut b, u.view[1]);

    push_f(&mut b, u.time);
    push_f(&mut b, u.scroll);
    push_f(&mut b, u.pointer[0]);
    push_f(&mut b, u.pointer[1]);

    push_i(&mut b, layer as i32);
    push_i(&mut b, u.mode);
    push_f(&mut b, u.amp);
    push_f(&mut b, u.light);

    push3(&mut b, u.canvas);
    push3(&mut b, u.ink);
    push3(&mut b, u.terra);
    push3(&mut b, u.sage);

    push_f(&mut b, u.cyan[0]);
    push_f(&mut b, u.cyan[1]);
    push_f(&mut b, u.cyan[2]);
    push_i(&mut b, u.count);

    push_f(&mut b, 0.0);
    push_f(&mut b, 0.0);
    push_f(&mut b, 0.0);
    push_f(&mut b, 0.0);

    debug_assert_eq!(b.len(), UBO_BYTES as usize);
    b
}

#[cfg(test)]
mod tests {
    use super::pack_ubo;
    use crate::render::Uniforms;
    use crate::shaders::Layer;

    fn sample_uniforms(ground: f32) -> Uniforms {
        Uniforms {
            view: [1280.0, 800.0],
            time: 0.0,
            scroll: 0.0,
            pointer: [0.0, 0.0],
            mode: 2,
            amp: 1.0,
            light: 1.0,
            canvas: [1.0, 1.0, 1.0],
            ink: [0.0, 0.0, 0.0],
            terra: [0.5, 0.3, 0.2],
            sage: [0.3, 0.4, 0.3],
            cyan: [0.2, 0.5, 0.6],
            win: [0.0; crate::shaders::MAX_WINDOWS * 4],
            meta: [0.0; crate::shaders::MAX_WINDOWS * 4],
            count: 0,
            dmg: [0.0; crate::shaders::MAX_DAMAGE * 4],
            dmg_age: [0.0; crate::shaders::MAX_DAMAGE],
            ground,
        }
    }

    #[test]
    fn ground_is_packed_at_byte_12() {
        let bytes = pack_ubo(&sample_uniforms(994.0), Layer::Backdrop, [0.0, 0.0], 0.5, 884.0, 497.0);
        assert_eq!(bytes.len(), 160);
        let ground = f32::from_le_bytes(bytes[12..16].try_into().unwrap());
        assert_eq!(ground, 994.0);
    }
}
