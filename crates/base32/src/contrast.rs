//! WCAG relative luminance / contrast helpers for palette gates.

use crate::Rgb8;

fn lin(c: f32) -> f32 {
    let c = c / 255.0;
    if c <= 0.04045 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

pub fn relative_luminance(rgb: &Rgb8) -> f32 {
    0.2126 * lin(rgb.r as f32) + 0.7152 * lin(rgb.g as f32) + 0.0722 * lin(rgb.b as f32)
}

pub fn contrast_ratio(a: &Rgb8, b: &Rgb8) -> f32 {
    let (l1, l2) = (relative_luminance(a), relative_luminance(b));
    let (hi, lo) = if l1 > l2 { (l1, l2) } else { (l2, l1) };
    (hi + 0.05) / (lo + 0.05)
}

pub fn passes_aa_normal(fg: &Rgb8, bg: &Rgb8) -> bool {
    contrast_ratio(fg, bg) >= 4.5
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn black_white() {
        let w = Rgb8 {
            r: 255,
            g: 255,
            b: 255,
        };
        let k = Rgb8 { r: 0, g: 0, b: 0 };
        assert!(contrast_ratio(&w, &k) > 20.0);
    }
}
