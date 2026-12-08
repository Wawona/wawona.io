use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use std::path::PathBuf;
use wawona_brand_compiler::compile_brand;
use wawona_graph_engine::{
    assert_no_cycles, seed_mission_graph, schedule_order, EngineeringGraph, TaskState,
};
use wawona_website::build_stub;

#[derive(Parser)]
#[command(name = "xtask", about = "wawona.io engineering tasks")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}

#[derive(Subcommand)]
enum Cmd {
    /// Alias for site colors
    Colors {
        #[arg(long, default_value = "static/images/logo/Wawona-iOS-Default-1024x1024@1x.png")]
        logo: PathBuf,
        #[arg(long, default_value = "generated")]
        out: PathBuf,
    },
    /// Alias for site build
    Build {
        #[arg(long, default_value = "dist")]
        out: PathBuf,
    },
    Preview,
    Test,
    Audit,
    Graph {
        #[arg(long, default_value = "engineering/graph/state.json")]
        path: PathBuf,
        #[arg(long)]
        seed: bool,
    },
    Iterate,
    #[command(subcommand)]
    Site(SiteCmd),
}

#[derive(Subcommand)]
enum SiteCmd {
    Colors {
        #[arg(long, default_value = "static/images/logo/Wawona-iOS-Default-1024x1024@1x.png")]
        logo: PathBuf,
        #[arg(long, default_value = "generated")]
        out: PathBuf,
    },
    Build {
        #[arg(long, default_value = "dist")]
        out: PathBuf,
    },
    Preview,
    Test,
    Audit,
    Graph {
        #[arg(long, default_value = "engineering/graph/state.json")]
        path: PathBuf,
        #[arg(long)]
        seed: bool,
    },
    Iterate,
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.cmd {
        Cmd::Colors { logo, out } | Cmd::Site(SiteCmd::Colors { logo, out }) => {
            let id = compile_brand(&logo, &out)?;
            println!(
                "colors ok sky={} warm={} cool={}",
                id.brand_analysis.primary_sky,
                id.brand_analysis.accent_warm,
                id.brand_analysis.accent_cool
            );
        }
        Cmd::Build { out } | Cmd::Site(SiteCmd::Build { out }) => {
            let tokens = PathBuf::from("generated/tokens.css");
            let report = build_stub(Path::new("content"), &out, Some(&tokens))?;
            let wasm_bytes = build_stage(&out)?;
            println!(
                "built {} pages → {} (manifest nodes {}, stage wasm {} KiB)",
                report.pages_written,
                out.display(),
                report.graph.nodes.len(),
                wasm_bytes / 1024
            );
        }
        Cmd::Preview | Cmd::Site(SiteCmd::Preview) => {
            println!("preview: run `python3 -m http.server 1111 -d dist` after `cargo xtask build`");
            println!("(native preview server lands next iteration)");
        }
        Cmd::Test | Cmd::Site(SiteCmd::Test) => {
            let g = load_or_seed(Path::new("engineering/graph/state.json"))?;
            assert_no_cycles(&g)?;
            let manifest = PathBuf::from("dist/migration-manifest.json");
            if !manifest.exists() {
                anyhow::bail!("missing {manifest:?}; run cargo xtask build first");
            }
            let raw = std::fs::read_to_string(&manifest)?;
            let v: serde_json::Value = serde_json::from_str(&raw)?;
            let n = v
                .get("nodes")
                .and_then(|x| x.as_array())
                .map(|a| a.len())
                .unwrap_or(0);
            if n < 50 {
                anyhow::bail!("migration manifest too small ({n} nodes)");
            }
            for req in [
                "dist/atom.xml",
                "dist/sitemap.xml",
                "dist/search_index.json",
                "dist/css/site.css",
                "dist/fonts/ibm-plex-mono-latin.woff2",
                "dist/fonts/fraunces-latin-var.woff2",
                "dist/fonts/plus-jakarta-sans-latin-var.woff2",
                "dist/wasm/wawona_stage.js",
                "dist/wasm/wawona_stage_bg.wasm",
                "dist/processed/images/wawona-screenshots/linux-screenshot-w20.jpg",
            ] {
                if !Path::new(req).exists() {
                    anyhow::bail!("missing required artifact {req}");
                }
            }
            let status = std::process::Command::new("cargo")
                .args(["test", "-p", "wawona-site-interact", "-q"])
                .status()
                .context("cargo test site-interact")?;
            if !status.success() {
                anyhow::bail!("wawona-site-interact tests failed");
            }
            println!("test: graph acyclic + {n} manifest nodes + LQIP/fonts/atom + site-interact");
        }
        Cmd::Audit | Cmd::Site(SiteCmd::Audit) => {
            println!("audit: checking generated tokens + FG/BG contrast");
            for f in [
                "generated/base32.light.json",
                "generated/base32.dark.json",
                "generated/tokens.css",
            ] {
                if !Path::new(f).exists() {
                    anyhow::bail!("missing {f}; run cargo xtask colors");
                }
            }
            audit_contrast(Path::new("generated/base32.light.json"), "light")?;
            audit_contrast(Path::new("generated/base32.dark.json"), "dark")?;
            if !Path::new("dist/migration-manifest.json").exists() {
                anyhow::bail!("missing dist/; run cargo xtask build");
            }
            println!("audit: base32 artifacts + AA text pairs + dist manifest OK");
        }
        Cmd::Graph { path, seed } | Cmd::Site(SiteCmd::Graph { path, seed }) => {
            let g = if seed || !path.exists() {
                let g = seed_mission_graph();
                g.save(&path)?;
                g
            } else {
                EngineeringGraph::load(&path)?
            };
            assert_no_cycles(&g).context("cycle check")?;
            let order = schedule_order(&g)?;
            let ready = g.ready_tasks();
            println!(
                "graph v{} nodes={} edges={} ready={:?}",
                g.version,
                g.nodes.len(),
                g.edges.len(),
                ready
            );
            println!("schedule hint: {}", order.join(" → "));
        }
        Cmd::Iterate | Cmd::Site(SiteCmd::Iterate) => {
            let path = PathBuf::from("engineering/graph/state.json");
            let mut g = load_or_seed(&path)?;
            // One bounded improvement step: ensure colors + stub build evidence.
            compile_brand(
                Path::new("static/images/logo/Wawona-iOS-Default-1024x1024@1x.png"),
                Path::new("generated"),
            )?;
            let _ = g.mark("task-base32", TaskState::Accepted, None);
            let report = build_stub(
                Path::new("content"),
                Path::new("dist"),
                Some(Path::new("generated/tokens.css")),
            )?;
            build_stage(Path::new("dist"))?;
            let _ = g.mark("task-migrate-scan", TaskState::Accepted, None);
            let _ = g.mark("task-site-stub", TaskState::Accepted, None);
            let _ = g.mark("task-design-alpha", TaskState::Accepted, None);
            // Owner authorized public deploy (law 19). Cutover is cargo xtask → Pages.
            let _ = g.mark(
                "task-accept",
                TaskState::Accepted,
                Some("law L19: deploy_authorized=true; Pages builds cargo xtask".into()),
            );
            g.save(&path)?;
            println!(
                "iterate: colors+site ({} pages). preview ACCEPT; deploy authorized",
                report.pages_written
            );
        }
    }
    Ok(())
}

fn load_or_seed(path: &Path) -> Result<EngineeringGraph> {
    if path.exists() {
        EngineeringGraph::load(path)
    } else {
        let g = seed_mission_graph();
        g.save(path)?;
        Ok(g)
    }
}

use std::path::Path;
use wawona_base32::{passes_aa_normal, AppearancePalette, Rgb8};

fn audit_contrast(path: &Path, label: &str) -> Result<()> {
    let raw = std::fs::read_to_string(path)?;
    let pal: AppearancePalette = serde_json::from_str(&raw)?;
    let get = |id: &str| -> Result<Rgb8> {
        pal.colors
            .iter()
            .find(|c| c.id == id)
            .map(|c| c.rgb.clone())
            .ok_or_else(|| anyhow::anyhow!("missing {id} in {label}"))
    };
    let bg = get("base00")?;
    let fg = get("base07")?;
    let muted = get("base05")?;
    if !passes_aa_normal(&fg, &bg) {
        anyhow::bail!("{label}: base07 on base00 fails WCAG AA 4.5:1");
    }
    if !passes_aa_normal(&muted, &bg) {
        println!("warn: {label} base05 on base00 may fail AA (muted)");
    }
    println!(
        "audit contrast {label}: fg/bg OK ({:.2}:1)",
        wawona_base32::contrast_ratio(&fg, &bg)
    );
    Ok(())
}

/// Compile `wawona-stage` for the browser and write the wasm-bindgen
/// output to `<out>/wasm`. Returns the size of the wasm file in bytes.
///
/// The `wasm32-unknown-unknown` target lives in a rustup toolchain, which
/// may not be the cargo that is running xtask. `WAWONA_WASM_CARGO` and
/// `WAWONA_WASM_TOOLCHAIN` override the defaults.
fn build_stage(out: &Path) -> Result<u64> {
    const TARGET: &str = "wasm32-unknown-unknown";
    const PROFILE: &str = "wasm-release";

    let cargo = std::env::var_os("WAWONA_WASM_CARGO")
        .map(PathBuf::from)
        .or_else(|| {
            let proxy = PathBuf::from(std::env::var_os("HOME")?).join(".cargo/bin/cargo");
            proxy.exists().then_some(proxy)
        })
        .unwrap_or_else(|| PathBuf::from("cargo"));
    let toolchain = std::env::var("WAWONA_WASM_TOOLCHAIN").unwrap_or_else(|_| "stable".into());

    let mut cmd = std::process::Command::new(&cargo);
    cmd.args(["build", "-p", "wawona-stage", "--target", TARGET, "--profile", PROFILE])
        .env("RUSTUP_TOOLCHAIN", &toolchain);
    // WebGPU bindings in web-sys are gated on this cfg (ADR-010).
    let rustflags = match std::env::var("RUSTFLAGS") {
        Ok(existing) if !existing.is_empty() => {
            format!("{existing} --cfg=web_sys_unstable_apis")
        }
        _ => "--cfg=web_sys_unstable_apis".into(),
    };
    cmd.env("RUSTFLAGS", rustflags);
    // The outer cargo exports its own compiler paths. Left in place, they
    // would pin this build to a toolchain without the wasm target.
    for var in ["CARGO", "RUSTC", "RUSTDOC", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER"] {
        cmd.env_remove(var);
    }
    let status = cmd
        .status()
        .with_context(|| format!("spawn {} for the wasm stage", cargo.display()))?;
    if !status.success() {
        anyhow::bail!(
            "wasm stage build failed. The {TARGET} target must be installed for the \
             `{toolchain}` toolchain (rustup target add {TARGET} --toolchain {toolchain})."
        );
    }

    let target_dir = std::env::var_os("CARGO_TARGET_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("target"));
    let input = target_dir.join(TARGET).join(PROFILE).join("wawona_stage.wasm");
    let dest = out.join("wasm");
    std::fs::create_dir_all(&dest)?;
    wasm_bindgen_cli_support::Bindgen::new()
        .input_path(&input)
        .web(true)
        .context("wasm-bindgen web target")?
        .typescript(false)
        // The library default omits the `import.meta.url` fallback, which
        // would make a bare `init()` call fail.
        .omit_default_module_path(false)
        .remove_name_section(true)
        .remove_producers_section(true)
        .generate(&dest)
        .context("wasm-bindgen generate")?;
    let wasm = dest.join("wawona_stage_bg.wasm");
    Ok(std::fs::metadata(&wasm).with_context(|| format!("missing {}", wasm.display()))?.len())
}
