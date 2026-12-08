# Autonomous website engineering (wawona.io)

Replaces Zola with a Rust static generator. Public deploy authorized (`deploy_authorized = true`); GitHub Pages builds `cargo xtask` on `master`.

## Quick start

```bash
cargo xtask colors    # Base32 from canonical logo → generated/
cargo xtask build     # content/ → dist/ (Alpha shell + markdown)
cargo xtask graph --seed
cargo xtask iterate   # bounded improve step
python3 -m http.server 1111 -d dist
```

## Layout

| Path | Role |
|------|------|
| `crates/base32` | Image → Base32 OKLCH compiler |
| `crates/brand-compiler` | Brand orchestration |
| `crates/content-engine` | Content scan + markdown |
| `crates/website` | HTML shell (Alpha accepted provisionally) |
| `crates/graph-engine` | Persistent task graph |
| `xtask` | CLI |
| `engineering/` | Laws, graph, evidence, agents |
| `design/candidates/` | Competing design briefs + prototypes |
| `content/` | Authoring (Zola-compatible markdown) |

Zola (`config.toml`, `themes/apollo`) stays until migration parity is verified.
