//! Shader sources and the uniform table shared with `render`.
//!
//! WebGL2 uses GLSL ES 3.00 (`stage.frag`). WebGPU uses WGSL (`stage.wgsl`).
//! See ADR-010.

/// Fullscreen triangle from `gl_VertexID`. No buffers.
pub const VERT: &str = include_str!("fullscreen.vert");

/// Backdrop, glass and demo layers in one program (WebGL2).
pub const FRAG: &str = include_str!("stage.frag");

/// WebGPU / wgpu entry (WGSL). Wired when `navigator.gpu` is available.
pub const WGSL: &str = include_str!("stage.wgsl");

/// Layer selector, the value of `u_layer`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Layer {
    Backdrop = 0,
    Glass = 1,
    Demo = 2,
}

/// Windows the glass layer can draw. Matches the array sizes in the shader.
pub const MAX_WINDOWS: usize = 4;
/// Damage rectangles the debug view can show.
pub const MAX_DAMAGE: usize = 4;

/// Uniform slots. The discriminant indexes [`UNIFORM_NAMES`] and the
/// location table in `render::Surface`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum U {
    Res,
    Px,
    Origin,
    View,
    Time,
    Scroll,
    Pointer,
    Layer,
    Mode,
    Amp,
    Light,
    Canvas,
    Ink,
    Terra,
    Sage,
    Cyan,
    Win,
    Meta,
    Count,
    Dmg,
    DmgAge,
    Ground,
}

pub const UNIFORM_NAMES: [&str; 22] = [
    "u_res",
    "u_px",
    "u_origin",
    "u_view",
    "u_time",
    "u_scroll",
    "u_pointer",
    "u_layer",
    "u_mode",
    "u_amp",
    "u_light",
    "u_canvas",
    "u_ink",
    "u_terra",
    "u_sage",
    "u_cyan",
    "u_win",
    "u_meta",
    "u_count",
    "u_dmg",
    "u_dmgAge",
    "u_ground",
];

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_uniform_is_declared_in_the_shader() {
        for name in UNIFORM_NAMES {
            let declared = FRAG.lines().any(|l| {
                let l = l.trim_start();
                l.starts_with("uniform ")
                    && l.split(|c: char| !(c.is_alphanumeric() || c == '_'))
                        .any(|tok| tok == name)
            });
            assert!(declared, "{name} is not declared in stage.frag");
        }
        assert_eq!(UNIFORM_NAMES[U::Ground as usize], "u_ground");
        assert_eq!(UNIFORM_NAMES[U::Win as usize], "u_win");
    }

    #[test]
    fn shader_declares_no_uniform_the_table_misses() {
        let declared = FRAG
            .lines()
            .filter(|l| l.trim_start().starts_with("uniform "))
            .count();
        assert_eq!(declared, UNIFORM_NAMES.len());
    }

    #[test]
    fn array_sizes_match() {
        assert!(FRAG.contains(&format!("u_win[{MAX_WINDOWS}]")));
        assert!(FRAG.contains(&format!("u_dmg[{MAX_DAMAGE}]")));
        assert!(VERT.starts_with("#version 300 es"));
        assert!(FRAG.starts_with("#version 300 es"));
        assert!(WGSL.contains("@fragment"));
        assert!(WGSL.contains("fn fs_main"));
    }
}
