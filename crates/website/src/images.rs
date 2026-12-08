//! Build-time `resize_image` / LQIP parity for Zola `macros/image.html`.

use anyhow::{Context, Result};
use image::imageops::FilterType;
use image::DynamicImage;
use std::collections::HashMap;
use std::fs;
use std::io::Cursor;
use std::path::{Path, PathBuf};

const DEFAULT_WIDTHS: &[u32] = &[400, 800, 1200];
const LQIP_WIDTH: u32 = 20;
const LQIP_QUALITY: u8 = 20;
const VARIANT_QUALITY: u8 = 78;

#[derive(Debug, Clone)]
pub struct ProcessedImage {
    #[allow(dead_code)]
    pub original_url: String,
    pub lqip_url: String,
    pub fallback_url: String,
    pub srcset: String,
    pub width: u32,
    pub height: u32,
    pub aspect: String,
}

/// Resize one static image into `out_dir/processed/...` JPEG variants + 20px LQIP.
pub fn process_static_image(
    static_rel: &str,
    out_dir: &Path,
    widths: &[u32],
) -> Result<Option<ProcessedImage>> {
    let rel = static_rel.trim_start_matches('/');
    let src = Path::new("static").join(rel);
    if !src.exists() {
        return Ok(None);
    }
    let img = image::open(&src).with_context(|| format!("open {}", src.display()))?;
    let (ow, oh) = (img.width(), img.height());
    let stem = Path::new(rel)
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("img");
    let parent = Path::new(rel)
        .parent()
        .map(|p| p.to_path_buf())
        .unwrap_or_else(|| PathBuf::from(""));
    let proc_dir = out_dir.join("processed").join(&parent);
    fs::create_dir_all(&proc_dir)?;

    let lqip_name = format!("{stem}-w{LQIP_WIDTH}.jpg");
    let lqip_path = proc_dir.join(&lqip_name);
    write_jpeg_fit_width_cached(&src, &img, LQIP_WIDTH, LQIP_QUALITY, &lqip_path)?;

    let mut srcset_parts = Vec::new();
    let mut last_url = String::new();
    let mut sorted: Vec<u32> = widths.to_vec();
    sorted.sort_unstable();
    sorted.dedup();
    for w in sorted {
        let name = format!("{stem}-w{w}.jpg");
        let path = proc_dir.join(&name);
        write_jpeg_fit_width_cached(&src, &img, w, VARIANT_QUALITY, &path)?;
        let url = if parent.as_os_str().is_empty() {
            format!("/processed/{name}")
        } else {
            format!(
                "/processed/{}/{name}",
                parent.to_string_lossy().replace('\\', "/")
            )
        };
        srcset_parts.push(format!("{url} {w}w"));
        last_url = url;
    }

    let lqip_url = if parent.as_os_str().is_empty() {
        format!("/processed/{lqip_name}")
    } else {
        format!(
            "/processed/{}/{}",
            parent.to_string_lossy().replace('\\', "/"),
            lqip_name
        )
    };

    // Also keep original under its static path (caller copies).
    Ok(Some(ProcessedImage {
        original_url: format!("/{rel}"),
        lqip_url,
        fallback_url: last_url,
        srcset: srcset_parts.join(", "),
        width: ow,
        height: oh,
        aspect: format!("{ow} / {oh}"),
    }))
}

fn fresher_than(dest: &Path, src: &Path) -> bool {
    match (fs::metadata(dest), fs::metadata(src)) {
        (Ok(d), Ok(s)) => match (d.modified(), s.modified()) {
            (Ok(dm), Ok(sm)) => dm >= sm && d.len() > 0,
            _ => false,
        },
        _ => false,
    }
}

fn write_jpeg_fit_width_cached(
    src: &Path,
    img: &DynamicImage,
    width: u32,
    quality: u8,
    dest: &Path,
) -> Result<()> {
    if fresher_than(dest, src) {
        return Ok(());
    }
    let resized = if img.width() <= width {
        img.clone()
    } else {
        let h = ((img.height() as f64) * (width as f64) / (img.width() as f64)).round() as u32;
        let h = h.max(1);
        // Triangle is fast enough for CI; Lanczos was ~3 min debug for 14 shots.
        img.resize_exact(width, h, FilterType::Triangle)
    };
    let mut buf = Cursor::new(Vec::new());
    let mut enc = image::codecs::jpeg::JpegEncoder::new_with_quality(&mut buf, quality);
    let rgb = resized.to_rgb8();
    enc.encode(
        rgb.as_raw(),
        rgb.width(),
        rgb.height(),
        image::ExtendedColorType::Rgb8,
    )
    .with_context(|| format!("encode {}", dest.display()))?;
    fs::write(dest, buf.into_inner())?;
    Ok(())
}

/// Process every gallery `local_image` path. Keyed by gallery id and by URL path.
pub fn process_gallery(
    gallery: &wawona_content_engine::GalleryFile,
    out_dir: &Path,
) -> Result<HashMap<String, ProcessedImage>> {
    let mut by_id = HashMap::new();
    for (id, e) in &gallery.entries {
        let Some(path) = e.local_image.as_deref() else {
            continue;
        };
        if let Some(p) = process_static_image(path, out_dir, DEFAULT_WIDTHS)? {
            by_id.insert(id.clone(), p);
        }
    }
    Ok(by_id)
}

pub fn optimized_picture_html(p: &ProcessedImage, alt: &str, priority: bool) -> String {
    let loading = if priority {
        "fetchpriority=\"high\" loading=\"eager\" decoding=\"sync\""
    } else {
        "loading=\"lazy\" decoding=\"async\""
    };
    // Gallery grid cards are ~half the page; deck cards similar. Lazy-load
    // offscreen shots and clear the LQIP after decode so a crop cannot leak it.
    format!(
        r##"<div class="next-image-wrapper" style="aspect-ratio: {aspect}; background-image: url('{lqip}');">
  <picture>
    <source type="image/jpeg" srcset="{srcset}" sizes="(max-width: 768px) 92vw, (max-width: 1100px) 45vw, 28rem"/>
    <img class="next-image-target" src="{fallback}" alt="{alt}" width="{w}" height="{h}" {loading} onload="this.closest('.next-image-wrapper')?.classList.add('is-loaded')"/>
  </picture>
</div>
"##,
        aspect = p.aspect,
        lqip = p.lqip_url,
        srcset = p.srcset,
        fallback = p.fallback_url,
        alt = alt,
        w = p.width,
        h = p.height,
        loading = loading,
    )
}
