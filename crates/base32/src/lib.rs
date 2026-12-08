//! Deterministic image-driven Base32 color compiler for Wawona.
//!
//! Pipeline: decode → sRGB sample (alpha-aware) → OKLab → seeded k-means →
//! OKLCH synthesis of 32 roles for light and dark appearances.

mod contrast;

pub use contrast::{contrast_ratio, passes_aa_normal, relative_luminance};

use anyhow::{anyhow, bail, Context, Result};
use image::RgbaImage;
use palette::{FromColor, IntoColor, Oklab, Oklch, Srgb};
use rand::rngs::StdRng;
use rand::seq::SliceRandom;
use rand::SeedableRng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::fs;
use std::path::Path;

pub const COMPILER_VERSION: &str = "1.0.0";
pub const BASE32_COUNT: usize = 32;
const SEED: u64 = 0x5741_574F_4E41_4233; // "WAWONAB3"
const MAX_SAMPLES: usize = 48_000;
const K_MEANS_K: usize = 12;
const K_MEANS_ITERS: usize = 24;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Rgb8 {
    pub r: u8,
    pub g: u8,
    pub b: u8,
}

impl Rgb8 {
    pub fn from_f32(r: f32, g: f32, b: f32) -> Self {
        Self {
            r: (r.clamp(0.0, 1.0) * 255.0).round() as u8,
            g: (g.clamp(0.0, 1.0) * 255.0).round() as u8,
            b: (b.clamp(0.0, 1.0) * 255.0).round() as u8,
        }
    }

    pub fn hex(&self) -> String {
        format!("#{:02x}{:02x}{:02x}", self.r, self.g, self.b)
    }

    pub fn to_oklch(&self) -> Oklch {
        let srgb = Srgb::new(
            self.r as f32 / 255.0,
            self.g as f32 / 255.0,
            self.b as f32 / 255.0,
        );
        Oklch::from_color(srgb.into_linear())
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Base32Color {
    pub id: String,
    pub hex: String,
    pub rgb: Rgb8,
    pub oklch: [f32; 3],
    pub origin: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct AppearancePalette {
    pub appearance: String,
    pub colors: Vec<Base32Color>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ClusterReport {
    pub population: usize,
    pub hex: String,
    pub oklch: [f32; 3],
    pub score: f32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct BrandAnalysis {
    pub compiler_version: String,
    pub source_path: String,
    pub source_sha256: String,
    pub width: u32,
    pub height: u32,
    pub sampled_pixels: usize,
    pub clusters: Vec<ClusterReport>,
    pub primary_sky: String,
    pub accent_warm: String,
    pub accent_cool: String,
    pub structure: String,
}

#[derive(Clone, Debug)]
struct Sample {
    lab: Oklab,
    weight: f32,
}

pub fn hash_file(path: &Path) -> Result<String> {
    let bytes = fs::read(path).with_context(|| format!("read {}", path.display()))?;
    let mut h = Sha256::new();
    h.update(&bytes);
    Ok(hex::encode(h.finalize()))
}

pub fn compile(path: &Path) -> Result<(AppearancePalette, AppearancePalette, BrandAnalysis)> {
    let img = image::open(path)
        .with_context(|| format!("open {}", path.display()))?
        .into_rgba8();
    let sha = hash_file(path)?;
    let samples = sample_pixels(&img)?;
    if samples.len() < 32 {
        bail!("too few opaque samples from {}", path.display());
    }
    let clusters = kmeans_oklab(&samples, K_MEANS_K, SEED)?;
    let ranked = rank_clusters(&clusters);
    let (sky, warm, cool, structure) = pick_brand_anchors(&ranked)?;

    let light = synthesize_appearance("light", &sky, &warm, &cool, &structure);
    let dark = synthesize_appearance("dark", &sky, &warm, &cool, &structure);

    let analysis = BrandAnalysis {
        compiler_version: COMPILER_VERSION.to_string(),
        source_path: path.display().to_string(),
        source_sha256: sha,
        width: img.width(),
        height: img.height(),
        sampled_pixels: samples.len(),
        clusters: ranked
            .iter()
            .map(|c| ClusterReport {
                population: c.population,
                hex: c.rgb.hex(),
                oklch: [c.oklch.l, c.oklch.chroma, c.oklch.hue.into_positive_degrees()],
                score: c.score,
            })
            .collect(),
        primary_sky: sky.hex(),
        accent_warm: warm.hex(),
        accent_cool: cool.hex(),
        structure: structure.hex(),
    };

    Ok((light, dark, analysis))
}

fn sample_pixels(img: &RgbaImage) -> Result<Vec<Sample>> {
    let (w, h) = img.dimensions();
    let step = ((w as usize * h as usize) / MAX_SAMPLES).max(1);
    let mut out = Vec::with_capacity(MAX_SAMPLES);
    let mut i = 0usize;
    for (x, _y, px) in img.enumerate_pixels() {
        i += 1;
        if i % step != 0 {
            continue;
        }
        let [r, g, b, a] = px.0;
        if a < 16 {
            continue;
        }
        // Soft-weight near-transparent and extreme specular whites slightly down.
        let alpha_w = a as f32 / 255.0;
        let lum = 0.2126 * (r as f32) + 0.7152 * (g as f32) + 0.0722 * (b as f32);
        let specular_pen = if lum > 250.0 && (x as f32 / w as f32) > 0.15 {
            0.35
        } else {
            1.0
        };
        let srgb = Srgb::new(r as f32 / 255.0, g as f32 / 255.0, b as f32 / 255.0);
        let lab: Oklab = srgb.into_linear().into_color();
        out.push(Sample {
            lab,
            weight: alpha_w * specular_pen,
        });
        if out.len() >= MAX_SAMPLES {
            break;
        }
    }
    if out.is_empty() {
        bail!("no samples");
    }
    Ok(out)
}

#[derive(Clone)]
struct Cluster {
    lab: Oklab,
    population: usize,
    weight: f32,
    rgb: Rgb8,
    oklch: Oklch,
    score: f32,
}

fn kmeans_oklab(samples: &[Sample], k: usize, seed: u64) -> Result<Vec<Cluster>> {
    let mut rng = StdRng::seed_from_u64(seed);
    let mut centers: Vec<Oklab> = Vec::with_capacity(k);
    // Deterministic farthest-point-ish init from shuffled indices.
    let mut idxs: Vec<usize> = (0..samples.len()).collect();
    idxs.shuffle(&mut rng);
    centers.push(samples[idxs[0]].lab);
    while centers.len() < k {
        let mut best_i = idxs[0];
        let mut best_d = -1.0f32;
        for &i in &idxs {
            let s = samples[i].lab;
            let d = centers
                .iter()
                .map(|c| oklab_dist2(s, *c))
                .fold(f32::INFINITY, f32::min);
            if d > best_d {
                best_d = d;
                best_i = i;
            }
        }
        centers.push(samples[best_i].lab);
    }

    let mut assign = vec![0usize; samples.len()];
    for _ in 0..K_MEANS_ITERS {
        for (i, s) in samples.iter().enumerate() {
            let mut best = 0usize;
            let mut best_d = f32::INFINITY;
            for (ci, c) in centers.iter().enumerate() {
                let d = oklab_dist2(s.lab, *c);
                if d < best_d {
                    best_d = d;
                    best = ci;
                }
            }
            assign[i] = best;
        }
        let mut sum = vec![(0.0f32, 0.0f32, 0.0f32, 0.0f32); k];
        for (i, s) in samples.iter().enumerate() {
            let a = assign[i];
            let w = s.weight;
            sum[a].0 += s.lab.l * w;
            sum[a].1 += s.lab.a * w;
            sum[a].2 += s.lab.b * w;
            sum[a].3 += w;
        }
        for (ci, c) in centers.iter_mut().enumerate() {
            if sum[ci].3 > 0.0 {
                *c = Oklab::new(
                    sum[ci].0 / sum[ci].3,
                    sum[ci].1 / sum[ci].3,
                    sum[ci].2 / sum[ci].3,
                );
            }
        }
    }

    let mut pop = vec![0usize; k];
    let mut wsum = vec![0.0f32; k];
    for (i, s) in samples.iter().enumerate() {
        pop[assign[i]] += 1;
        wsum[assign[i]] += s.weight;
    }

    let mut clusters = Vec::new();
    for (ci, c) in centers.into_iter().enumerate() {
        if pop[ci] == 0 {
            continue;
        }
        let srgb: Srgb = c.into_color();
        let rgb = Rgb8::from_f32(srgb.red, srgb.green, srgb.blue);
        let oklch = Oklch::from_color(c);
        clusters.push(Cluster {
            lab: c,
            population: pop[ci],
            weight: wsum[ci],
            rgb,
            oklch,
            score: 0.0,
        });
    }
    Ok(clusters)
}

fn oklab_dist2(a: Oklab, b: Oklab) -> f32 {
    let dl = a.l - b.l;
    let da = a.a - b.a;
    let db = a.b - b.b;
    dl * dl + da * da + db * db
}

fn rank_clusters(clusters: &[Cluster]) -> Vec<Cluster> {
    let max_pop = clusters.iter().map(|c| c.weight).fold(1.0f32, f32::max);
    let mut ranked: Vec<Cluster> = clusters
        .iter()
        .cloned()
        .map(|mut c| {
            let chroma = c.oklch.chroma;
            let pop = c.weight / max_pop;
            // Prefer chromatic brand colors and large populations; soft-penalize near-black.
            let dark_pen = if c.oklch.l < 0.12 { 0.4 } else { 1.0 };
            c.score = (0.45 * pop + 0.55 * chroma.clamp(0.0, 0.4) / 0.4) * dark_pen;
            c
        })
        .collect();
    ranked.sort_by(|a, b| {
        b.score
            .partial_cmp(&a.score)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| b.population.cmp(&a.population))
            .then_with(|| a.rgb.hex().cmp(&b.rgb.hex()))
    });
    ranked
}

fn pick_brand_anchors(ranked: &[Cluster]) -> Result<(Rgb8, Rgb8, Rgb8, Rgb8)> {
    let mut sky = None;
    let mut warm = None;
    let mut cool = None;
    let mut structure = None;

    for c in ranked {
        let h = c.oklch.hue.into_positive_degrees();
        let chroma = c.oklch.chroma;
        let l = c.oklch.l;
        // Sky: blue-ish, mid chroma, mid-high L
        if sky.is_none() && chroma > 0.04 && (190.0..270.0).contains(&h) && l > 0.45 {
            sky = Some(c.rgb.clone());
        }
        // Warm orb / deck: orange-red
        if warm.is_none() && chroma > 0.06 && ((h < 60.0) || (h > 330.0)) {
            warm = Some(c.rgb.clone());
        }
        // Cool orb: prefer cyan/azure distinct from sky mass (higher L or chroma).
        if cool.is_none()
            && chroma > 0.1
            && (195.0..255.0).contains(&h)
            && l > 0.6
            && sky
                .as_ref()
                .map(|s| {
                    let ds = (c.rgb.r as i16 - s.r as i16).abs()
                        + (c.rgb.g as i16 - s.g as i16).abs()
                        + (c.rgb.b as i16 - s.b as i16).abs();
                    ds > 40
                })
                .unwrap_or(true)
        {
            cool = Some(c.rgb.clone());
        }
        // Structure: near-white low chroma high L
        if structure.is_none() && chroma < 0.05 && l > 0.85 {
            structure = Some(c.rgb.clone());
        }
    }

    let sky = sky
        .or_else(|| ranked.first().map(|c| c.rgb.clone()))
        .ok_or_else(|| anyhow!("no sky"))?;
    let warm = warm.unwrap_or_else(|| Rgb8 { r: 255, g: 140, b: 40 });
    let cool = cool.unwrap_or_else(|| Rgb8 { r: 80, g: 180, b: 255 });
    let structure = structure.unwrap_or(Rgb8 {
        r: 245,
        g: 248,
        b: 252,
    });
    Ok((sky, warm, cool, structure))
}

fn synthesize_appearance(
    appearance: &str,
    sky: &Rgb8,
    warm: &Rgb8,
    cool: &Rgb8,
    structure: &Rgb8,
) -> AppearancePalette {
    let dark = appearance == "dark";
    let mut colors = Vec::with_capacity(BASE32_COUNT);

    // base00-07 neutrals: lightness ladder toward structure/sky mix
    let sky_l = sky.to_oklch();
    let struct_l = structure.to_oklch();
    for i in 0..8 {
        let t = i as f32 / 7.0;
        let l = if dark {
            0.12 + t * 0.78
        } else {
            0.98 - t * 0.72
        };
        let chroma = if dark {
            0.01 + (1.0 - t) * 0.02
        } else {
            0.008 + t * 0.015
        };
        let hue = sky_l.hue;
        let rgb = oklch_to_rgb(l, chroma, hue.into_positive_degrees());
        colors.push(role(
            i,
            rgb,
            if i == 0 || i == 7 {
                "transformed"
            } else {
                "synthesized"
            },
        ));
    }

    // base08-0F primary semantic accents
    let warm_l = warm.to_oklch();
    let cool_l = cool.to_oklch();
    let accents = [
        (warm, "extracted"),               // 08 error/warm
        (warm, "transformed"),             // 09 warning
        (&shift_l(warm, 0.08), "synthesized"), // 0A
        (cool, "extracted"),               // 0B info/cool
        (cool, "transformed"),             // 0C link
        (sky, "extracted"),                // 0D primary brand
        (&mix_rgb(sky, cool, 0.5), "synthesized"), // 0E
        (structure, "extracted"),          // 0F
    ];
    for (i, (rgb, origin)) in accents.into_iter().enumerate() {
        colors.push(role(8 + i, rgb.clone(), origin));
    }

    // base10-17 muted accents
    for i in 0..8 {
        let src = if i % 2 == 0 { warm_l } else { cool_l };
        let l = if dark { 0.45 } else { 0.55 };
        let chroma = src.chroma * 0.45;
        let rgb = oklch_to_rgb(l, chroma, src.hue.into_positive_degrees() + i as f32 * 3.0);
        colors.push(role(16 + i, rgb, "synthesized"));
    }

    // base18-1F bright accents
    for i in 0..8 {
        let src = if i < 4 { warm_l } else { cool_l };
        let l = if dark { 0.72 } else { 0.68 };
        let chroma = (src.chroma * 1.15).min(0.22);
        let rgb = oklch_to_rgb(l, chroma, src.hue.into_positive_degrees() + i as f32 * 2.0);
        colors.push(role(24 + i, rgb, "synthesized"));
    }

    // Ensure exactly 32 and monotonic-ish neutrals already by construction.
    debug_assert_eq!(colors.len(), BASE32_COUNT);
    let _ = struct_l;
    AppearancePalette {
        appearance: appearance.to_string(),
        colors,
    }
}

fn role(index: usize, rgb: Rgb8, origin: &str) -> Base32Color {
    let o = rgb.to_oklch();
    Base32Color {
        id: format!("base{:02X}", index),
        hex: rgb.hex(),
        rgb,
        oklch: [o.l, o.chroma, o.hue.into_positive_degrees()],
        origin: origin.to_string(),
    }
}

fn oklch_to_rgb(l: f32, chroma: f32, hue_deg: f32) -> Rgb8 {
    let oklch = Oklch::new(l.clamp(0.0, 1.0), chroma.max(0.0), hue_deg);
    // Gamut map by chroma reduction until sRGB in-range.
    let mut c = oklch.chroma;
    for _ in 0..24 {
        let candidate = Oklch::new(oklch.l, c, oklch.hue);
        let srgb: Srgb = candidate.into_color();
        if (0.0..=1.0).contains(&srgb.red)
            && (0.0..=1.0).contains(&srgb.green)
            && (0.0..=1.0).contains(&srgb.blue)
        {
            return Rgb8::from_f32(srgb.red, srgb.green, srgb.blue);
        }
        c *= 0.92;
    }
    let srgb: Srgb = Oklch::new(oklch.l, 0.0, oklch.hue).into_color();
    Rgb8::from_f32(srgb.red, srgb.green, srgb.blue)
}

fn shift_l(rgb: &Rgb8, delta: f32) -> Rgb8 {
    let o = rgb.to_oklch();
    oklch_to_rgb(o.l + delta, o.chroma, o.hue.into_positive_degrees())
}

fn mix_rgb(a: &Rgb8, b: &Rgb8, t: f32) -> Rgb8 {
    Rgb8 {
        r: ((a.r as f32) * (1.0 - t) + (b.r as f32) * t).round() as u8,
        g: ((a.g as f32) * (1.0 - t) + (b.g as f32) * t).round() as u8,
        b: ((a.b as f32) * (1.0 - t) + (b.b as f32) * t).round() as u8,
    }
}

pub fn write_outputs(
    out_dir: &Path,
    light: &AppearancePalette,
    dark: &AppearancePalette,
    analysis: &BrandAnalysis,
) -> Result<()> {
    fs::create_dir_all(out_dir)?;
    fs::write(
        out_dir.join("base32.light.json"),
        serde_json::to_string_pretty(light)?,
    )?;
    fs::write(
        out_dir.join("base32.dark.json"),
        serde_json::to_string_pretty(dark)?,
    )?;
    fs::write(
        out_dir.join("brand-analysis.json"),
        serde_json::to_string_pretty(analysis)?,
    )?;

    let css = emit_tokens_css(light, dark);
    fs::write(out_dir.join("tokens.css"), css)?;
    let rs = emit_tokens_rs(light, dark);
    fs::write(out_dir.join("tokens.rs"), rs)?;

    let report = serde_json::json!({
        "compiler_version": COMPILER_VERSION,
        "source_sha256": analysis.source_sha256,
        "light_count": light.colors.len(),
        "dark_count": dark.colors.len(),
        "primary_sky": analysis.primary_sky,
        "accent_warm": analysis.accent_warm,
        "accent_cool": analysis.accent_cool,
    });
    fs::write(
        out_dir.join("palette-report.json"),
        serde_json::to_string_pretty(&report)?,
    )?;
    Ok(())
}

fn emit_tokens_css(light: &AppearancePalette, dark: &AppearancePalette) -> String {
    let mut s = String::from("/* Generated by wawona-base32 — do not edit */\n:root {\n");
    for c in &light.colors {
        s.push_str(&format!("  --{}: {};\n", c.id, c.hex));
    }
    // Semantic aliases (light)
    s.push_str(&semantic_css(light, false));
    s.push_str("}\n\n@media (prefers-color-scheme: dark) {\n:root {\n");
    for c in &dark.colors {
        s.push_str(&format!("  --{}: {};\n", c.id, c.hex));
    }
    s.push_str(&semantic_css(dark, true));
    s.push_str("}\n}\n\n[data-theme=\"light\"] {\n");
    for c in &light.colors {
        s.push_str(&format!("  --{}: {};\n", c.id, c.hex));
    }
    s.push_str(&semantic_css(light, false));
    s.push_str("}\n\n[data-theme=\"dark\"] {\n");
    for c in &dark.colors {
        s.push_str(&format!("  --{}: {};\n", c.id, c.hex));
    }
    s.push_str(&semantic_css(dark, true));
    s.push_str("}\n");
    s
}

fn parse_hex_rgb(hex: &str) -> Option<Rgb8> {
    let h = hex.trim().trim_start_matches('#');
    if h.len() != 6 {
        return None;
    }
    let r = u8::from_str_radix(&h[0..2], 16).ok()?;
    let g = u8::from_str_radix(&h[2..4], 16).ok()?;
    let b = u8::from_str_radix(&h[4..6], 16).ok()?;
    Some(Rgb8 { r, g, b })
}

/// Darken (light mode) or lighten (dark mode) until AA normal text contrast vs background.
fn accessible_link_hex(candidate: &str, bg: &str, dark: bool) -> String {
    let Some(mut rgb) = parse_hex_rgb(candidate) else {
        return candidate.to_string();
    };
    let Some(bg_rgb) = parse_hex_rgb(bg) else {
        return candidate.to_string();
    };
    for _ in 0..24 {
        if passes_aa_normal(&rgb, &bg_rgb) {
            return rgb.hex();
        }
        let mut lch = rgb.to_oklch();
        if dark {
            lch.l = (lch.l + 0.04).clamp(0.0, 1.0);
        } else {
            lch.l = (lch.l - 0.04).clamp(0.0, 1.0);
        }
        let srgb: Srgb<f32> = Srgb::from_color(lch);
        rgb = Rgb8::from_f32(srgb.red, srgb.green, srgb.blue);
    }
    // Fail closed to ink / paper extremes.
    if dark {
        g_fallback_light()
    } else {
        g_fallback_dark()
    }
}

fn g_fallback_dark() -> String {
    "#1c252f".into()
}
fn g_fallback_light() -> String {
    "#f5f9fe".into()
}

fn semantic_css(p: &AppearancePalette, dark: bool) -> String {
    let g = |id: &str| {
        p.colors
            .iter()
            .find(|c| c.id == id)
            .map(|c| c.hex.as_str())
            .unwrap_or("#000000")
    };
    let bg = g("base00");
    let paper = bg;
    // Prefer sky primary for links; cool accent often fails AA on light paper.
    let link = accessible_link_hex(g("base0D"), bg, dark);
    let focus = accessible_link_hex(g("base0C"), bg, dark);
    // Button fill must clear AA against light label (paper).
    let button_bg = accessible_link_hex(g("base0D"), paper, dark);
    let button_fg = paper.to_string();
    format!(
        "  --brand-primary: {};\n  --brand-secondary: {};\n  --bg: {};\n  --bg-elevated: {};\n  --bg-recessed: {};\n  --fg: {};\n  --fg-muted: {};\n  --link: {};\n  --border: {};\n  --nav-bg: {};\n  --button-bg: {};\n  --button-fg: {};\n  --focus: {};\n  --selection-bg: {};\n  --success: {};\n  --warning: {};\n  --error: {};\n  --info: {};\n  --code-bg: {};\n",
        button_bg,
        g("base0E"),
        bg,
        g("base01"),
        g("base02"),
        g("base07"),
        g("base05"),
        link,
        g("base03"),
        g("base01"),
        button_bg,
        button_fg,
        focus,
        g("base02"),
        g("base0B"),
        g("base09"),
        g("base08"),
        g("base0C"),
        g("base01"),
    )
}

fn emit_tokens_rs(light: &AppearancePalette, dark: &AppearancePalette) -> String {
    let mut s = String::from("// @generated by wawona-base32\n");
    s.push_str("pub mod light {\n");
    for c in &light.colors {
        s.push_str(&format!(
            "    pub const {}: &str = \"{}\";\n",
            c.id.to_uppercase(),
            c.hex
        ));
    }
    s.push_str("}\npub mod dark {\n");
    for c in &dark.colors {
        s.push_str(&format!(
            "    pub const {}: &str = \"{}\";\n",
            c.id.to_uppercase(),
            c.hex
        ));
    }
    s.push_str("}\n");
    s
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn oklch_roundtrip_in_gamut() {
        let rgb = oklch_to_rgb(0.7, 0.1, 240.0);
        assert!(rgb.r > 0 || rgb.g > 0 || rgb.b > 0);
    }
}
