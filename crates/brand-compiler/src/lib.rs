//! Brand identity compiler (geometry hooks + Base32 orchestration).

use anyhow::Result;
use serde::Serialize;
use std::path::Path;
use wawona_base32::{compile, write_outputs, BrandAnalysis};

#[derive(Serialize)]
pub struct VisualIdentity {
    pub brand_analysis: BrandAnalysis,
    pub geometry_notes: Vec<&'static str>,
}

pub fn compile_brand(logo: &Path, out: &Path) -> Result<VisualIdentity> {
    let (light, dark, analysis) = compile(logo)?;
    write_outputs(out, &light, &dark, &analysis)?;
    let identity = VisualIdentity {
        brand_analysis: analysis,
        geometry_notes: vec![
            "Primary mass: bilateral suspension bridge silhouette",
            "Dual tower orbs establish warm/cool polarity",
            "Sky field is the brand ground, not a decorative gradient",
            "Reflection axis suggests calm horizontal reading rhythm",
        ],
    };
    std::fs::write(
        out.join("visual-identity.json"),
        serde_json::to_string_pretty(&identity)?,
    )?;
    Ok(identity)
}
