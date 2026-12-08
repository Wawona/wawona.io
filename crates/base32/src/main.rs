use anyhow::Result;
use std::env;
use std::path::PathBuf;
use wawona_base32::{compile, write_outputs};

fn main() -> Result<()> {
    let mut args = env::args().skip(1);
    let logo = PathBuf::from(
        args.next()
            .unwrap_or_else(|| "static/images/logo/Wawona-iOS-Default-1024x1024@1x.png".into()),
    );
    let out = PathBuf::from(args.next().unwrap_or_else(|| "generated".into()));
    let (light, dark, analysis) = compile(&logo)?;
    write_outputs(&out, &light, &dark, &analysis)?;
    println!(
        "base32 {} → {} (sky={} warm={} cool={})",
        analysis.source_sha256, out.display(), analysis.primary_sky, analysis.accent_warm, analysis.accent_cool
    );
    Ok(())
}
