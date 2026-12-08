#version 300 es
// wawona.io stage shader.
//
// One program, three layers, selected by u_layer:
//   0  backdrop   topographic contours through an ordered dither, grain,
//                 pointer glow, sequoia silhouettes at the page bottom
//   1  glass      refractive window panes for the toy compositor
//   2  demo       the cube inside the "shader demo" client window
//
// Every layer works in viewport CSS pixels with the origin at the top left,
// so the glass layer can sample exactly the backdrop that sits behind it.
precision highp float;

uniform vec2  u_res;      // drawing buffer size, buffer px
uniform float u_px;       // buffer px per CSS px
uniform vec2  u_origin;   // canvas top left, viewport CSS px
uniform vec2  u_view;     // viewport size, CSS px
uniform float u_time;     // seconds
uniform float u_scroll;   // page scroll, CSS px
uniform vec2  u_pointer;  // viewport CSS px, far off screen when unknown
uniform int   u_layer;
uniform int   u_mode;     // 1 soft, 2 full, 3 damage
uniform float u_amp;      // 1 on the landing page, lower behind long prose
uniform float u_light;    // 1 in the Sunlit Granite theme
uniform vec3  u_canvas;
uniform vec3  u_ink;
uniform vec3  u_terra;
uniform vec3  u_sage;
uniform vec3  u_cyan;
uniform vec4  u_win[4];   // x, y, w, h in viewport CSS px, back to front
uniform vec4  u_meta[4];  // focus, opacity, corner radius, unused
uniform int   u_count;
uniform vec4  u_dmg[4];   // damage rectangles, viewport CSS px
uniform float u_dmgAge[4];// 1 fresh, 0 expired
uniform float u_ground;   // page bottom, viewport CSS px

out vec4 o_color;

const float CELL = 2.0;       // dither cell, CSS px
const float PARALLAX = 0.35;  // backdrop scroll speed relative to the page
const float LEVELS = 14.0;    // contour intervals across the height range

// ---------------------------------------------------------------- noise --

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
    float a = 0.5;
    float s = 0.0;
    for (int i = 0; i < 4; i++) {
        s += a * vnoise(p);
        p = mat2(1.6, 1.2, -1.2, 1.6) * p;
        a *= 0.5;
    }
    return s / 0.9375;
}

// --------------------------------------------------------------- dither --
// Recursive Bayer: bayer2 is the 2x2 matrix, each step doubles the size.

float bayer2(vec2 a) {
    a = floor(a);
    return fract(a.x / 2.0 + a.y * a.y * 0.75);
}
#define bayer4(a) (bayer2(0.5 * (a)) * 0.25 + bayer2(a))
#define bayer8(a) (bayer4(0.5 * (a)) * 0.25 + bayer2(a))

// -------------------------------------------------------------- terrain --

float height(vec2 w) {
    vec2 q = w * 0.0017 + vec2(u_time * 0.006, u_time * 0.004);
    vec2 warp = vec2(vnoise(q * 1.7 + 11.3), vnoise(q * 1.7 - 7.1));
    return fbm(q + (warp - 0.5) * 0.9);
}

float trees(vec2 p, float gy, float spacing, float scale, float seed) {
    float id = floor(p.x / spacing);
    float m = 0.0;
    for (int k = -1; k <= 1; k++) {
        float i = id + float(k);
        float r = hash(vec2(i, seed));
        float r2 = hash(vec2(i, seed + 7.0));
        if (r2 < 0.22) continue;
        float cx = (i + 0.5 + (r - 0.5) * 0.55) * spacing;
        float H = (210.0 + 190.0 * r2) * scale;
        float dx = abs(p.x - cx);
        // Trunk: bare for the lower half and flared at the base.
        float tw = (6.0 + 5.0 * r) * scale * (1.0 + 0.9 * smoothstep(H * 0.2, 0.0, gy));
        float trunk = step(dx, tw) * step(gy, H * 0.8);
        // Crown: a rounded column on the upper half, in loose tiers.
        float cy = (gy - H * 0.42) / (H * 0.58);
        float cw = (26.0 + 16.0 * r) * scale
            * sqrt(clamp(1.0 - cy, 0.0, 1.0)) * smoothstep(-0.02, 0.26, cy);
        cw *= 0.8 + 0.2 * sin(gy * 0.085 / scale + r * 40.0);
        float crown = step(dx, cw) * step(0.0, cy);
        m = max(m, max(trunk, crown));
    }
    return m;
}

// The backdrop at viewport position p. Deterministic in p, so the glass
// layer can call it with a refracted position.
vec3 scene(vec2 p) {
    vec2 cell = floor(p / CELL);
    vec2 q = cell * CELL;
    vec2 world = q + vec2(0.0, u_scroll * PARALLAX);
    float th4 = bayer4(cell);
    float th8 = bayer8(cell);

    float h = height(world);
    const float E = 4.0;
    vec2 g = vec2(height(world + vec2(E, 0.0)) - h,
                  height(world + vec2(0.0, E)) - h) / E;

    float lv = h * LEVELS;
    float f = fract(lv);
    float dist = min(f, 1.0 - f) / max(length(g) * LEVELS, 1e-5);
    float index = step(mod(floor(lv + 0.5), 5.0), 0.5);

    float pd = distance(p, u_pointer);
    float glow = exp(-pd * pd / (190.0 * 190.0));

    if (u_mode == 3) {
        // Debug view: bare contours and the tile grid, no dither.
        vec3 col = u_canvas * (u_light > 0.5 ? 0.97 : 0.6);
        vec2 tile = step(mod(q, 64.0), vec2(CELL - 0.5));
        col = mix(col, u_cyan, 0.07 * max(tile.x, tile.y));
        float line = step(dist, mix(1.0, 1.8, index));
        col = mix(col, u_cyan, line * mix(0.42, 0.9, index));
        return col;
    }

    float soft = u_mode == 1 ? 0.6 : 1.0;
    float amp = u_amp * soft;

    // Hillshade, quantized to three tones by the 8x8 matrix.
    vec3 lo = u_light > 0.5 ? mix(u_canvas, u_ink, 0.085) : u_canvas * 0.66;
    vec3 hi = u_light > 0.5 ? mix(u_canvas, vec3(1.0), 0.7) : mix(u_canvas, u_ink, 0.06);
    float shade = dot(normalize(vec3(-g * 260.0, 1.0)), normalize(vec3(-0.55, -0.6, 0.58)));
    float tone = clamp(0.5 + (shade - 0.58) * 1.5 * amp, 0.0, 1.0);
    float q3 = floor(tone * 2.0 + th8) * 0.5;
    vec3 col = q3 < 0.25 ? lo : (q3 < 0.75 ? u_canvas : hi);

    // Valleys pick up lichen.
    float valley = smoothstep(0.46, 0.24, h) * 0.55 * amp;
    col = mix(col, u_sage, 0.2 * step(th8, valley));

    // Low sun from the upper right, as a halftone.
    vec2 sc = vec2(u_view.x * 0.84, 90.0 - u_scroll * PARALLAX);
    float sun = 1.0 - clamp(length((p - sc) / vec2(max(u_view.x * 0.62, 420.0), 560.0)), 0.0, 1.0);
    col = mix(col, u_terra, 0.17 * step(th8, sun * sun * 0.6 * amp));

    // The pointer warms the ground around it.
    col = mix(col, u_terra, 0.14 * step(th4, glow * 0.3 * amp));

    // Contour lines. Every fifth is an index line in terracotta.
    float width = mix(1.1, 2.1, index);
    float line = step(th4, smoothstep(width + 1.2, width - 0.6, dist));
    float ink = (mix(0.13, 0.5, index) + glow * 0.4) * amp;
    col = mix(col, mix(u_ink, u_terra, index), line * clamp(ink, 0.0, 0.9));

    // Sequoias stand on the last pixels of the page.
    float gy = u_ground - q.y;
    if (gy > -40.0 && gy < 520.0) {
        float far = trees(q + vec2(u_scroll * 0.04, 0.0), gy - 26.0, 86.0, 0.72, 3.0);
        float near = trees(q, gy, 148.0, 1.0, 19.0);
        float ridge = step(gy, 36.0 + 24.0 * vnoise(vec2(q.x * 0.008, 4.0)));
        float wash = smoothstep(520.0, 80.0, max(gy, 0.0)) * (u_light > 0.5 ? 0.4 : 0.28);
        float aFar = u_light > 0.5 ? 0.7 : 0.55;
        float aNear = u_light > 0.5 ? 0.95 : 0.78;
        vec3 farCol = mix(u_canvas, mix(u_sage, u_ink, 0.45), aFar);
        vec3 nearCol = mix(u_canvas, mix(u_sage, u_ink, 0.55), aNear);
        col = mix(col, mix(u_sage, u_ink, 0.35), wash);
        col = mix(col, farCol, far * step(th4, 0.45));
        col = mix(col, nearCol, max(near, ridge));
    }

    // Film grain: animated at 24 fps in full mode, still in soft mode.
    float tick = u_mode == 2 ? floor(u_time * 24.0) : 0.0;
    col += (hash(cell + tick * 17.13) - 0.5) * 0.034 * soft;
    return col;
}

// ---------------------------------------------------------------- glass --

float sdRound(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r;
}

vec2 sdNormal(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    vec2 n = (q.x > 0.0 && q.y > 0.0)
        ? normalize(q)
        : (q.x > q.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0));
    return n * sign(p);
}

vec3 paneTint() {
    return u_light > 0.5 ? mix(u_canvas, vec3(1.0), 0.55) : mix(u_canvas, u_ink, 0.085);
}

// Backdrop plus the flat tint of every window stacked below `upto`. Used as
// the thing a pane refracts, so a window seen through another still reads.
vec3 behind(vec2 p, int upto) {
    vec3 col = scene(p);
    for (int j = 0; j < 4; j++) {
        if (j >= upto) break;
        vec4 r = u_win[j];
        float a = u_meta[j].y;
        float d = sdRound(p - (r.xy + r.zw * 0.5), r.zw * 0.5, u_meta[j].z);
        col = mix(col, paneTint(), 0.5 * a * smoothstep(1.0, -1.0, d));
    }
    return col;
}

vec4 over(vec4 dst, vec4 src) {
    return src + dst * (1.0 - src.a);
}

vec4 glass(vec2 p) {
    vec4 acc = vec4(0.0);
    for (int i = 0; i < 4; i++) {
        if (i >= u_count) break;
        vec4 r = u_win[i];
        float focus = u_meta[i].x;
        float op = u_meta[i].y;
        float rad = u_meta[i].z;
        if (op < 0.004) continue;
        vec2 c = r.xy + r.zw * 0.5;
        vec2 hs = r.zw * 0.5;
        float d = sdRound(p - c, hs, rad);

        if (u_mode == 3) {
            // Debug view: surface extents only.
            float edge = smoothstep(1.6, 0.4, abs(d + 0.8));
            float fill = smoothstep(1.0, -1.0, d) * 0.07;
            float a = max(edge * mix(0.55, 1.0, focus), fill) * op;
            acc = over(acc, vec4(u_cyan * a, a));
            continue;
        }

        // Shadow, deeper under the focused window.
        float sd = sdRound(p - c - vec2(0.0, 16.0), hs, rad);
        float sh = 1.0 - smoothstep(-10.0, 46.0, sd);
        sh = sh * sh * mix(0.36, 0.6, focus) * op * (u_light > 0.5 ? 0.42 : 1.0);
        acc = over(acc, vec4(0.0, 0.0, 0.0, sh));
        if (d > 1.0) continue;

        // The rim is a lens: it bends what is behind it toward the inside,
        // a little further for red than for blue.
        vec2 n = sdNormal(p - c, hs, rad);
        float lens = smoothstep(-28.0, 0.0, d);
        lens *= lens;
        vec2 bend = n * lens * 26.0;
        vec2 fc = floor(p * u_px);
        vec2 frost = (vec2(hash(fc), hash(fc + 91.7)) - 0.5) * mix(7.0, 3.0, lens);
        vec3 bg;
        if (lens > 0.012) {
            bg = vec3(behind(p - bend * 1.3 + frost, i).r,
                      behind(p - bend + frost, i).g,
                      behind(p - bend * 0.7 + frost, i).b);
        } else {
            bg = behind(p + frost, i);
        }

        vec3 col = mix(bg, paneTint(), mix(0.34, 0.1, lens));
        // Sheen along the upper edge.
        col += u_ink * 0.1 * lens * clamp(-n.y, 0.0, 1.0) * (1.0 - u_light);
        // One-pixel rim: cyan on the focused window.
        float rim = smoothstep(1.5, 0.3, abs(d + 0.9));
        col = mix(col, mix(u_ink, u_cyan, focus), rim * mix(0.24, 0.85, focus));

        float a = smoothstep(1.0, -0.4, d) * op;
        acc = over(acc, vec4(col * a, a));
    }
    return acc;
}

// ----------------------------------------------------------------- demo --

mat3 rotY(float a) {
    float c = cos(a), s = sin(a);
    return mat3(c, 0.0, -s, 0.0, 1.0, 0.0, s, 0.0, c);
}

mat3 rotX(float a) {
    float c = cos(a), s = sin(a);
    return mat3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c);
}

vec3 demo(vec2 fc) {
    vec2 uv = (fc * 2.0 - u_res) / min(u_res.x, u_res.y);
    vec2 cell = floor(fc / (CELL * u_px));
    float th = bayer4(cell);

    // Floor: a dithered pool of light under the cube.
    vec3 base = u_light > 0.5 ? mix(u_canvas, u_ink, 0.9) : u_canvas * 0.6;
    float pool = 1.0 - clamp(length((uv - vec2(0.0, -0.62)) / vec2(1.25, 0.34)), 0.0, 1.0);
    vec3 col = mix(base, mix(base, u_sage, 0.42), step(th, pool * 0.7));

    float t = u_time * 0.6;
    mat3 R = rotX(0.52 + 0.14 * sin(t * 0.7)) * rotY(t);
    vec3 ro = R * vec3(0.0, 0.0, 3.6);
    vec3 rd = R * normalize(vec3(uv, -2.1));

    // Ray against an axis-aligned box in the cube's own frame.
    const vec3 B = vec3(0.78);
    vec3 inv = 1.0 / rd;
    vec3 t0 = (-B - ro) * inv;
    vec3 t1 = (B - ro) * inv;
    vec3 tmin = min(t0, t1);
    vec3 tmax = max(t0, t1);
    float tn = max(max(tmin.x, tmin.y), tmin.z);
    float tf = min(min(tmax.x, tmax.y), tmax.z);
    if (tn < tf && tn > 0.0) {
        vec3 hp = ro + rd * tn;
        vec3 face = vec3(equal(tmin, vec3(tn)));
        vec3 n = -sign(rd) * face;
        vec3 tintc = face.x > 0.5 ? u_terra : (face.y > 0.5 ? u_sage : mix(u_ink, u_canvas, 0.12));
        float lam = clamp(dot(n, R * normalize(vec3(0.45, 0.8, 0.55))), 0.0, 1.0);
        float lit = floor((0.18 + 0.82 * lam) * 3.0 + th) / 3.0;
        col = mix(tintc * 0.2, tintc, clamp(lit, 0.0, 1.0));
        // Edges: where two coordinates sit on the box surface.
        vec3 e = step(B - 0.035, abs(hp));
        float wire = step(1.5, e.x + e.y + e.z);
        col = mix(col, u_cyan, wire * 0.9);
    }
    return col;
}

// ----------------------------------------------------------------- main --

void main() {
    vec2 fc = vec2(gl_FragCoord.x, u_res.y - gl_FragCoord.y);
    vec2 p = u_origin + fc / u_px;

    if (u_layer == 2) {
        o_color = vec4(demo(gl_FragCoord.xy), 1.0);
        return;
    }
    if (u_layer == 1) {
        o_color = glass(p);
        return;
    }

    vec3 col = scene(p);
    if (u_mode == 3) {
        // Damage: every rectangle the page repainted, fading out.
        for (int i = 0; i < 4; i++) {
            float age = u_dmgAge[i];
            if (age <= 0.0) continue;
            vec4 r = u_dmg[i];
            vec2 c = r.xy + r.zw * 0.5;
            vec2 b = abs(p - c) - r.zw * 0.5;
            float d = max(b.x, b.y);
            float edge = step(abs(d), CELL);
            float fill = step(d, 0.0) * 0.16 * age;
            col = mix(col, u_cyan, max(edge * min(1.0, age * 2.0), fill));
        }
    }
    // Grove failsafe on the framebuffer bottom (gl_FragCoord Y-up).
    bool past_fold = u_scroll > u_view.y * 0.85;
    bool pinned = u_ground <= u_view.y + 1.0;
    if (past_fold || pinned) {
        float gy_fb = gl_FragCoord.y / max(u_px, 1.0);
        if (gy_fb > -20.0 && gy_fb < 480.0) {
            float far = trees(p + vec2(u_scroll * 0.04, 0.0), gy_fb - 26.0, 86.0, 0.72, 3.0);
            float near = trees(p, gy_fb, 148.0, 1.0, 19.0);
            float ridge = step(gy_fb, 36.0 + 24.0 * vnoise(vec2(p.x * 0.008, 4.0)));
            float wash = smoothstep(480.0, 60.0, max(gy_fb, 0.0)) * (u_light > 0.5 ? 0.48 : 0.32);
            vec3 nearCol = mix(u_canvas, mix(u_sage, u_ink, 0.55), u_light > 0.5 ? 0.95 : 0.8);
            vec3 farCol = mix(u_canvas, mix(u_sage, u_ink, 0.45), u_light > 0.5 ? 0.72 : 0.55);
            col = mix(col, mix(u_sage, u_ink, 0.4), wash);
            col = mix(col, farCol, far * 0.85);
            col = mix(col, nearCol, max(near, ridge));
        }
    }
    o_color = vec4(col, 1.0);
}
