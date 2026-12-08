// wawona.io stage shader (WGSL). WebGPU primary path (ADR-010).
// Port of stage.frag: backdrop dither, glass panes, demo cube.

struct Uniforms {
    // `ground` sits next to `px` (byte 12). Safari WebGPU was a suspect for
    // mis-reading a scalar after `cyan`/`count` at the tail of this UBO, which
    // left sequoias with a huge gy and an empty stand.
    res: vec2<f32>,
    px: f32,
    ground: f32,
    origin: vec2<f32>,
    view: vec2<f32>,
    time: f32,
    scroll: f32,
    pointer: vec2<f32>,
    layer: i32,
    mode: i32,
    amp: f32,
    light: f32,
    canvas: vec3<f32>,
    _pad1: f32,
    ink: vec3<f32>,
    _pad2: f32,
    terra: vec3<f32>,
    _pad3: f32,
    sage: vec3<f32>,
    _pad4: f32,
    cyan: vec3<f32>,
    count: i32,
    _pad5: f32,
    _pad6: f32,
    _pad7: f32,
    _pad8: f32,
}

@group(0) @binding(0) var<uniform> u: Uniforms;
@group(0) @binding(1) var<uniform> win: array<vec4<f32>, 4>;
// Named `wmeta` because `meta` is a reserved WGSL keyword.
@group(0) @binding(2) var<uniform> wmeta: array<vec4<f32>, 4>;
@group(0) @binding(3) var<uniform> dmg: array<vec4<f32>, 4>;
@group(0) @binding(4) var<uniform> dmg_age: array<vec4<f32>, 1>;

const CELL: f32 = 2.0;
const PARALLAX: f32 = 0.35;
const LEVELS: f32 = 14.0;

struct VsOut {
    @builtin(position) pos: vec4<f32>,
    @location(0) uv: vec2<f32>,
}

@vertex
fn vs_main(@builtin(vertex_index) idx: u32) -> VsOut {
    var p = array<vec2<f32>, 3>(
        vec2(-1.0, -1.0),
        vec2(3.0, -1.0),
        vec2(-1.0, 3.0),
    );
    var out: VsOut;
    out.pos = vec4(p[idx], 0.0, 1.0);
    out.uv = p[idx] * 0.5 + vec2(0.5);
    return out;
}

fn hash(p: vec2<f32>) -> f32 {
    var q = fract(vec3(p.xyx) * 0.1031);
    q = q + dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

fn vnoise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p);
    let uu = f * f * (3.0 - 2.0 * f);
    return mix(
        mix(hash(i), hash(i + vec2(1.0, 0.0)), uu.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), uu.x),
        uu.y,
    );
}

fn fbm(p_in: vec2<f32>) -> f32 {
    var p = p_in;
    var a = 0.5;
    var s = 0.0;
    let m = mat2x2(1.6, -1.2, 1.2, 1.6);
    for (var i = 0; i < 4; i++) {
        s += a * vnoise(p);
        p = m * p;
        a *= 0.5;
    }
    return s / 0.9375;
}

fn bayer2(a_in: vec2<f32>) -> f32 {
    let a = floor(a_in);
    return fract(a.x / 2.0 + a.y * a.y * 0.75);
}

fn bayer4(a: vec2<f32>) -> f32 {
    return bayer2(0.5 * a) * 0.25 + bayer2(a);
}

fn bayer8(a: vec2<f32>) -> f32 {
    return bayer4(0.5 * a) * 0.25 + bayer2(a);
}

fn height(w: vec2<f32>) -> f32 {
    let q = w * 0.0017 + vec2(u.time * 0.006, u.time * 0.004);
    let warp = vec2(vnoise(q * 1.7 + 11.3), vnoise(q * 1.7 - 7.1));
    return fbm(q + (warp - 0.5) * 0.9);
}

fn trees(p: vec2<f32>, gy: f32, spacing: f32, scale: f32, seed: f32) -> f32 {
    let id = floor(p.x / spacing);
    var m = 0.0;
    for (var k = -1; k <= 1; k++) {
        let i = id + f32(k);
        let r = hash(vec2(i, seed));
        let r2 = hash(vec2(i, seed + 7.0));
        if r2 < 0.22 {
            continue;
        }
        let cx = (i + 0.5 + (r - 0.5) * 0.55) * spacing;
        let H = (210.0 + 190.0 * r2) * scale;
        let dx = abs(p.x - cx);
        let tw = (6.0 + 5.0 * r) * scale * (1.0 + 0.9 * smoothstep(H * 0.2, 0.0, gy));
        let trunk = step(dx, tw) * step(gy, H * 0.8);
        let cy = (gy - H * 0.42) / (H * 0.58);
        var cw = (26.0 + 16.0 * r) * scale
            * sqrt(clamp(1.0 - cy, 0.0, 1.0)) * smoothstep(-0.02, 0.26, cy);
        cw *= 0.8 + 0.2 * sin(gy * 0.085 / scale + r * 40.0);
        let crown = step(dx, cw) * step(0.0, cy);
        m = max(m, max(trunk, crown));
    }
    return m;
}

fn scene(p: vec2<f32>) -> vec3<f32> {
    let cell = floor(p / CELL);
    let q = cell * CELL;
    let world = q + vec2(0.0, u.scroll * PARALLAX);
    let th4 = bayer4(cell);
    let th8 = bayer8(cell);

    let h = height(world);
    let E = 4.0;
    let g = vec2(height(world + vec2(E, 0.0)) - h, height(world + vec2(0.0, E)) - h) / E;

    let lv = h * LEVELS;
    let f = fract(lv);
    let dist = min(f, 1.0 - f) / max(length(g) * LEVELS, 1e-5);
    let index = step(floor(lv + 0.5) % 5.0, 0.5);

    let pd = distance(p, u.pointer);
    let glow = exp(-pd * pd / (190.0 * 190.0));

    if u.mode == 3 {
        var col = u.canvas * select(0.6, 0.97, u.light > 0.5);
        let tile = step(q % 64.0, vec2(CELL - 0.5));
        col = mix(col, u.cyan, 0.07 * max(tile.x, tile.y));
        let line = step(dist, mix(1.0, 1.8, index));
        col = mix(col, u.cyan, line * mix(0.42, 0.9, index));
        return col;
    }

    let soft = select(1.0, 0.6, u.mode == 1);
    let amp = u.amp * soft;

    let lo = select(u.canvas * 0.66, mix(u.canvas, u.ink, 0.085), u.light > 0.5);
    let hi = select(mix(u.canvas, u.ink, 0.06), mix(u.canvas, vec3(1.0), 0.7), u.light > 0.5);
    let shade = dot(normalize(vec3(-g * 260.0, 1.0)), normalize(vec3(-0.55, -0.6, 0.58)));
    let tone = clamp(0.5 + (shade - 0.58) * 1.5 * amp, 0.0, 1.0);
    let q3 = floor(tone * 2.0 + th8) * 0.5;
    var col = select(select(hi, u.canvas, q3 < 0.75), lo, q3 < 0.25);

    let valley = smoothstep(0.46, 0.24, h) * 0.55 * amp;
    col = mix(col, u.sage, 0.2 * step(th8, valley));

    let sc = vec2(u.view.x * 0.84, 90.0 - u.scroll * PARALLAX);
    let sun = 1.0 - clamp(length((p - sc) / vec2(max(u.view.x * 0.62, 420.0), 560.0)), 0.0, 1.0);
    col = mix(col, u.terra, 0.17 * step(th8, sun * sun * 0.6 * amp));

    col = mix(col, u.terra, 0.14 * step(th4, glow * 0.3 * amp));

    let width = mix(1.1, 2.1, index);
    let line = step(th4, smoothstep(width + 1.2, width - 0.6, dist));
    let ink = (mix(0.13, 0.5, index) + glow * 0.4) * amp;
    col = mix(col, mix(u.ink, u.terra, index), line * clamp(ink, 0.0, 0.9));

    // Sequoias at the page end. gy is height above the stand baseline.
    let gy = u.ground - q.y;
    if gy > -40.0 && gy < 520.0 {
        let far = trees(q + vec2(u.scroll * 0.04, 0.0), gy - 26.0, 86.0, 0.72, 3.0);
        let near = trees(q, gy, 148.0, 1.0, 19.0);
        let ridge = step(gy, 36.0 + 24.0 * vnoise(vec2(q.x * 0.008, 4.0)));
        // Soft wash under the crowns so a thin dither still reads as a grove.
        let wash = smoothstep(520.0, 80.0, max(gy, 0.0)) * select(0.28, 0.4, u.light > 0.5);
        let a_far = select(0.55, 0.7, u.light > 0.5);
        let a_near = select(0.78, 0.95, u.light > 0.5);
        let far_col = mix(u.canvas, mix(u.sage, u.ink, 0.45), a_far);
        let near_col = mix(u.canvas, mix(u.sage, u.ink, 0.55), a_near);
        col = mix(col, mix(u.sage, u.ink, 0.35), wash);
        col = mix(col, far_col, far * step(th4, 0.45));
        col = mix(col, near_col, max(near, ridge));
    }

    let tick = select(0.0, floor(u.time * 24.0), u.mode == 2);
    col += (hash(cell + tick * 17.13) - 0.5) * 0.034 * soft;
    return col;
}

fn sd_round(p: vec2<f32>, b: vec2<f32>, r: f32) -> f32 {
    let q = abs(p) - b + r;
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2(0.0))) - r;
}

fn sd_normal(p: vec2<f32>, b: vec2<f32>, r: f32) -> vec2<f32> {
    let q = abs(p) - b + r;
    let n = select(
        select(vec2(0.0, 1.0), vec2(1.0, 0.0), q.x > q.y),
        normalize(q),
        q.x > 0.0 && q.y > 0.0,
    );
    return n * sign(p);
}

fn pane_tint() -> vec3<f32> {
    return select(mix(u.canvas, u.ink, 0.085), mix(u.canvas, vec3(1.0), 0.55), u.light > 0.5);
}

fn behind(p: vec2<f32>, upto: i32) -> vec3<f32> {
    var col = scene(p);
    for (var j = 0; j < 4; j++) {
        if j >= upto {
            break;
        }
        let r = win[j];
        let a = wmeta[j].y;
        let d = sd_round(p - (r.xy + r.zw * 0.5), r.zw * 0.5, wmeta[j].z);
        col = mix(col, pane_tint(), 0.5 * a * smoothstep(1.0, -1.0, d));
    }
    return col;
}

fn over(dst: vec4<f32>, src: vec4<f32>) -> vec4<f32> {
    return src + dst * (1.0 - src.a);
}

fn glass(p: vec2<f32>) -> vec4<f32> {
    var acc = vec4(0.0);
    for (var i = 0; i < 4; i++) {
        if i >= u.count {
            break;
        }
        let r = win[i];
        let focus = wmeta[i].x;
        let op = wmeta[i].y;
        let rad = wmeta[i].z;
        if op < 0.004 {
            continue;
        }
        let c = r.xy + r.zw * 0.5;
        let hs = r.zw * 0.5;
        let d = sd_round(p - c, hs, rad);

        if u.mode == 3 {
            let edge = smoothstep(1.6, 0.4, abs(d + 0.8));
            let fill = smoothstep(1.0, -1.0, d) * 0.07;
            let a = max(edge * mix(0.55, 1.0, focus), fill) * op;
            acc = over(acc, vec4(u.cyan * a, a));
            continue;
        }

        let sd = sd_round(p - c - vec2(0.0, 16.0), hs, rad);
        var sh = 1.0 - smoothstep(-10.0, 46.0, sd);
        sh = sh * sh * mix(0.36, 0.6, focus) * op * select(1.0, 0.42, u.light > 0.5);
        acc = over(acc, vec4(0.0, 0.0, 0.0, sh));
        if d > 1.0 {
            continue;
        }

        let n = sd_normal(p - c, hs, rad);
        var lens = smoothstep(-28.0, 0.0, d);
        lens *= lens;
        let bend = n * lens * 26.0;
        let fc = floor(p * u.px);
        let frost = (vec2(hash(fc), hash(fc + 91.7)) - 0.5) * mix(7.0, 3.0, lens);
        var bg: vec3<f32>;
        if lens > 0.012 {
            bg = vec3(
                behind(p - bend * 1.3 + frost, i).r,
                behind(p - bend + frost, i).g,
                behind(p - bend * 0.7 + frost, i).b,
            );
        } else {
            bg = behind(p + frost, i);
        }

        var col = mix(bg, pane_tint(), mix(0.34, 0.1, lens));
        col += u.ink * 0.1 * lens * clamp(-n.y, 0.0, 1.0) * (1.0 - u.light);
        let rim = smoothstep(1.5, 0.3, abs(d + 0.9));
        col = mix(col, mix(u.ink, u.cyan, focus), rim * mix(0.24, 0.85, focus));

        let a = smoothstep(1.0, -0.4, d) * op;
        acc = over(acc, vec4(col * a, a));
    }
    return acc;
}

fn rot_y(a: f32) -> mat3x3<f32> {
    let c = cos(a);
    let s = sin(a);
    // Column-major, same as GLSL mat3(c,0,-s, 0,1,0, s,0,c).
    return mat3x3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c);
}

fn rot_x(a: f32) -> mat3x3<f32> {
    let c = cos(a);
    let s = sin(a);
    // Column-major, same as GLSL mat3(1,0,0, 0,c,s, 0,-s,c).
    return mat3x3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c);
}

fn demo(fc: vec2<f32>) -> vec3<f32> {
    let uv = (fc * 2.0 - u.res) / min(u.res.x, u.res.y);
    let cell = floor(fc / (CELL * u.px));
    let th = bayer4(cell);

    let base = select(u.canvas * 0.6, mix(u.canvas, u.ink, 0.9), u.light > 0.5);
    let pool = 1.0 - clamp(length((uv - vec2(0.0, -0.62)) / vec2(1.25, 0.34)), 0.0, 1.0);
    var col = mix(base, mix(base, u.sage, 0.42), step(th, pool * 0.7));

    let t = u.time * 0.6;
    let R = rot_x(0.52 + 0.14 * sin(t * 0.7)) * rot_y(t);
    let ro = R * vec3(0.0, 0.0, 3.6);
    let rd = R * normalize(vec3(uv, -2.1));

    let B = vec3(0.78);
    let inv = 1.0 / rd;
    let t0 = (-B - ro) * inv;
    let t1 = (B - ro) * inv;
    let tmin = min(t0, t1);
    let tmax = max(t0, t1);
    let tn = max(max(tmin.x, tmin.y), tmin.z);
    let tf = min(min(tmax.x, tmax.y), tmax.z);
    if tn < tf && tn > 0.0 {
        let hp = ro + rd * tn;
        let face = vec3(
            select(0.0, 1.0, tmin.x == tn),
            select(0.0, 1.0, tmin.y == tn),
            select(0.0, 1.0, tmin.z == tn),
        );
        let n = -sign(rd) * face;
        let tintc = select(
            select(mix(u.ink, u.canvas, 0.12), u.sage, face.y > 0.5),
            u.terra,
            face.x > 0.5,
        );
        let lam = clamp(dot(n, R * normalize(vec3(0.45, 0.8, 0.55))), 0.0, 1.0);
        let lit = floor((0.18 + 0.82 * lam) * 3.0 + th) / 3.0;
        col = mix(tintc * 0.2, tintc, clamp(lit, 0.0, 1.0));
        let e = step(B - 0.035, abs(hp));
        let wire = step(1.5, e.x + e.y + e.z);
        col = mix(col, u.cyan, wire * 0.9);
    }
    return col;
}

fn age_at(i: i32) -> f32 {
    let v = dmg_age[0];
    switch i {
        case 0: { return v.x; }
        case 1: { return v.y; }
        case 2: { return v.z; }
        default: { return v.w; }
    }
}

@fragment
fn fs_main(in: VsOut) -> @location(0) vec4<f32> {
    // WebGPU frag coords: top-left origin, Y down. Matches CSS origin after
    // the GLSL flip of gl_FragCoord (bottom-left).
    let p = u.origin + vec2(in.pos.x, in.pos.y) / max(u.px, 1.0);

    if u.layer == 2 {
        // Match WebGL gl_FragCoord (Y up from bottom) for the cube UV.
        let fc = vec2(in.pos.x, u.res.y - in.pos.y);
        return vec4(demo(fc), 1.0);
    }
    if u.layer == 1 {
        return glass(p);
    }

    var col = scene(p);
    if u.mode == 3 {
        for (var i = 0; i < 4; i++) {
            let age = age_at(i);
            if age <= 0.0 {
                continue;
            }
            let r = dmg[i];
            let c = r.xy + r.zw * 0.5;
            let b = abs(p - c) - r.zw * 0.5;
            let d = max(b.x, b.y);
            let edge = step(abs(d), CELL);
            let fill = step(d, 0.0) * 0.16 * age;
            col = mix(col, u.cyan, max(edge * min(1.0, age * 2.0), fill));
        }
    }
    // Grove failsafe on the framebuffer's last rows. Does not trust
    // u.ground (WebGPU tail/packing has been wrong before). Once the page
    // has scrolled past ~one viewport, paint the stand on the canvas bottom.
    let past_fold = u.scroll > u.view.y * 0.85;
    let pinned = u.ground <= u.view.y + 1.0;
    if past_fold || pinned {
        let gy_fb = (u.res.y - in.pos.y) / max(u.px, 1.0);
        if gy_fb > -20.0 && gy_fb < 480.0 {
            let far = trees(p + vec2(u.scroll * 0.04, 0.0), gy_fb - 26.0, 86.0, 0.72, 3.0);
            let near = trees(p, gy_fb, 148.0, 1.0, 19.0);
            let ridge = step(gy_fb, 36.0 + 24.0 * vnoise(vec2(p.x * 0.008, 4.0)));
            let wash = smoothstep(480.0, 60.0, max(gy_fb, 0.0)) * select(0.32, 0.48, u.light > 0.5);
            let near_col = mix(u.canvas, mix(u.sage, u.ink, 0.55), select(0.8, 0.95, u.light > 0.5));
            let far_col = mix(u.canvas, mix(u.sage, u.ink, 0.45), select(0.55, 0.72, u.light > 0.5));
            col = mix(col, mix(u.sage, u.ink, 0.4), wash);
            col = mix(col, far_col, far * 0.85);
            col = mix(col, near_col, max(near, ridge));
        }
    }
    return vec4(col, 1.0);
}
