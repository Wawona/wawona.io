//! Static HTML emitter: prerendered semantic pages that the `wawona-stage`
//! WASM crate enhances (ADR-009). Zola remains production until L11.

mod images;
mod landing;

use anyhow::Result;
use std::collections::HashMap;
use std::fs;
use std::path::Path;
use wawona_content_engine::{
    load_gallery, render_from_root, scan_content, screenshot_html, write_manifest, ContentGraph,
    GalleryFile, ShotMedia,
};

use crate::images::{optimized_picture_html, process_gallery, ProcessedImage};

pub struct SiteBuild {
    pub graph: ContentGraph,
    pub pages_written: usize,
}

pub fn build_stub(content_root: &Path, out_dir: &Path, tokens_css: Option<&Path>) -> Result<SiteBuild> {
    let graph = scan_content(content_root)?;
    fs::create_dir_all(out_dir)?;
    // Drop stale HTML trees so deleted docs do not linger across builds.
    let _ = fs::remove_dir_all(out_dir.join("docs"));
    write_manifest(&graph, &out_dir.join("migration-manifest.json"))?;
    let gallery = load_gallery(Path::new("data/gallery.toml")).unwrap_or_default();
    // Copy screenshot assets referenced by gallery + build LQIP / srcset variants.
    for e in gallery.entries.values() {
        if let Some(rel) = e.local_image.as_deref() {
            let rel = rel.trim_start_matches('/');
            let src = Path::new("static").join(rel);
            if src.exists() {
                let dest = out_dir.join(rel);
                if let Some(p) = dest.parent() {
                    fs::create_dir_all(p)?;
                }
                let _ = fs::copy(&src, &dest);
            }
        }
    }
    let processed = process_gallery(&gallery, out_dir).unwrap_or_default();
    let shot_media = shot_media_map(&processed);

    // Hand-authored tokens are the source of truth for the palette (ADR-009).
    // The Base32 compiler output stays available as a build artifact only.
    let _ = tokens_css;
    let css = [
        include_str!("styles/tokens.css"),
        include_str!("styles/base.css"),
        include_str!("styles/chrome.css"),
        include_str!("styles/home.css"),
        include_str!("styles/pages.css"),
    ]
    .join("\n");
    fs::create_dir_all(out_dir.join("css"))?;
    fs::write(out_dir.join("css/site.css"), css)?;

    // Copy canonical logo for shell
    let logo_src = Path::new("static/images/logo/Wawona-iOS-Default-1024x1024@1x.png");
    if logo_src.exists() {
        let dest_dir = out_dir.join("images/logo");
        fs::create_dir_all(&dest_dir)?;
        fs::copy(logo_src, dest_dir.join("Wawona-iOS-Default-1024x1024@1x.png"))?;
    }
    // Survey / download support assets (Zola static parity)
    for (src, dst) in [
        ("static/js/device-suggest.js", "js/device-suggest.js"),
        ("static/js/vendor/purify.min.js", "js/vendor/purify.min.js"),
        ("static/data/device-catalog.json", "data/device-catalog.json"),
        ("static/data/os-catalog.json", "data/os-catalog.json"),
        ("static/favicon.png", "favicon.png"),
        ("static/apple-touch-icon.png", "apple-touch-icon.png"),
        ("static/site.webmanifest", "site.webmanifest"),
        ("static/CNAME", "CNAME"),
        ("data/donation.json", "data/donation.json"),
        (
            "static/fonts/fraunces-latin-var.woff2",
            "fonts/fraunces-latin-var.woff2",
        ),
        (
            "static/fonts/plus-jakarta-sans-latin-var.woff2",
            "fonts/plus-jakarta-sans-latin-var.woff2",
        ),
        (
            "static/fonts/ibm-plex-mono-latin.woff2",
            "fonts/ibm-plex-mono-latin.woff2",
        ),
        (
            "static/fonts/ibm-plex-mono-latin-700.woff2",
            "fonts/ibm-plex-mono-latin-700.woff2",
        ),
        // Two glyphs the donation slider throws as particles.
        (
            "static/fonts/nerd/SymbolsNerdFont-Slider.woff2",
            "fonts/nerd/SymbolsNerdFont-Slider.woff2",
        ),
    ] {
        let src = Path::new(src);
        if src.exists() {
            let dest = out_dir.join(dst);
            if let Some(p) = dest.parent() {
                fs::create_dir_all(p)?;
            }
            fs::copy(src, dest)?;
        }
    }

    let mut pages = 0usize;
    for node in &graph.nodes {
        let rendered = render_from_root(content_root, &node.path)?;
        let rel = node.url.trim_matches('/');
        let dir = if rel.is_empty() {
            out_dir.to_path_buf()
        } else {
            out_dir.join(rel)
        };
        fs::create_dir_all(&dir)?;

        let is_home = node.url == "/";
        let mut body_html = rendered.body_html;
        if body_html.contains("<!--SHORTCODE:download_cards-->")
            || node.path == "download/_index.md"
            || body_html.contains("{{ download_cards() }}")
        {
            let cards = render_download_cards();
            body_html = body_html
                .replace("<!--SHORTCODE:download_cards-->", &cards)
                .replace("{{ download_cards() }}", &cards);
            if node.path == "download/_index.md"
                && (body_html.trim().is_empty()
                    || body_html.contains("{{ download_cards() }}")
                    || !body_html.contains("download-page"))
            {
                body_html = cards;
            }
        }
        if body_html.contains("<!--SHORTCODE:donate_form-->")
            || node.path == "donate/_index.md"
            || body_html.contains("{{ donate_form() }}")
        {
            let donate = render_donate_form();
            body_html = body_html
                .replace("<!--SHORTCODE:donate_form-->", &donate)
                .replace("{{ donate_form() }}", &donate);
            if node.path == "donate/_index.md"
                && (body_html.trim().is_empty()
                    || body_html.contains("{{ donate_form() }}")
                    || !body_html.contains("donate-page"))
            {
                body_html = donate;
            }
        }
        // Expand screenshot markers
        while let Some(start) = body_html.find("<!--SHORTCODE:screenshot:") {
            let after = start + "<!--SHORTCODE:screenshot:".len();
            if let Some(end) = body_html[after..].find("-->") {
                let id = body_html[after..after + end].to_string();
                let close = after + end + 3;
                let media = shot_media.get(&id);
                let html = screenshot_html(&gallery, &id, media);
                body_html = format!("{}{}{}", &body_html[..start], html, &body_html[close..]);
            } else {
                break;
            }
        }
        // Every inner page opens with its title, so the document always has
        // one top-level heading.
        let mut head = format!(
            "<h1 class=\"page-title\">{}</h1>",
            html_escape(&rendered.node.title)
        );
        // A post also says when it was published.
        if node.path.starts_with("posts/") && node.path != "posts/_index.md" {
            if let Some(date) = node.date.as_deref() {
                let date = html_escape(date);
                head.push_str(&format!(
                    "\n<p class=\"page-meta\">Published on <time datetime=\"{date}\">{date}</time>.</p>"
                ));
            }
        }
        let body = if is_home {
            format!(
                "{}{}",
                landing::home(&gallery, &processed),
                include_str!("shortcodes/lightbox.js.html")
            )
        } else if node.path == "download/_index.md" {
            format!("<div class=\"wide-page\">{head}\n{body_html}</div>")
        } else if node.path == "donate/_index.md" {
            format!("<div class=\"wide-page\">{head}\n{body_html}</div>")
        } else if node.path == "docs/_index.md" {
            format!(
                "<article class=\"wide-page docs-hub\">\n{head}\n{body_html}\n{}\n</article>\n",
                docs_hub_html(&graph)
            )
        } else if node.path == "posts/_index.md" {
            format!(
                "<article class=\"prose\">\n{head}\n{body_html}\n{}\n</article>\n",
                posts_listing_html(&graph)
            )
        } else if node.path == "docs/user/_index.md" || node.path == "docs/contributor/_index.md" {
            let prefix = node.path.trim_end_matches("_index.md");
            format!(
                "<article class=\"wide-page docs-hub\">\n{head}\n{body_html}\n{}\n</article>\n",
                section_cards_html(&graph, prefix)
            )
        } else if node.path == "gallery/_index.md" {
            format!(
                "<article class=\"wide-page\">\n{head}\n{body_html}\n{}\n</article>\n{}",
                gallery_index_html(&gallery, &processed),
                include_str!("shortcodes/lightbox.js.html")
            )
        } else if node.path.starts_with("gallery/") {
            format!(
                "<article class=\"prose\">\n{head}\n{body_html}\n</article>\n{}",
                include_str!("shortcodes/lightbox.js.html")
            )
        } else if node.path.starts_with("faq/") {
            format!(
                "<article class=\"prose faq-content\">\n{head}\n{}\n</article>\n{}",
                fix_faq_nested_interactive(&body_html),
                include_str!("shortcodes/faq_share.js.html")
            )
        } else {
            format!("<article class=\"prose\">\n{head}\n{body_html}\n</article>\n")
        };

        let html = page_shell(
            &rendered.node.title,
            &rendered.node.description,
            &rendered.node.url,
            &body,
            is_home,
        );
        fs::write(dir.join("index.html"), html)?;

        // Alias stubs (redirect meta)
        for alias in &node.aliases {
            let alias = alias.trim_matches('/');
            if alias.is_empty() {
                continue;
            }
            let adir = out_dir.join(alias);
            fs::create_dir_all(&adir)?;
            let redir = format!(
                "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"/><meta http-equiv=\"refresh\" content=\"0;url={target}\"/><link rel=\"canonical\" href=\"https://wawona.io{target}\"/><title>Redirect</title></head><body><p><a href=\"{target}\">Moved to {target}</a></p></body></html>\n",
                target = node.url
            );
            fs::write(adir.join("index.html"), redir)?;
        }
        pages += 1;
    }

    fs::write(
        out_dir.join("robots.txt"),
        "User-agent: *\nAllow: /\nSitemap: https://wawona.io/sitemap.xml\n",
    )?;
    fs::write(out_dir.join("sitemap.xml"), sitemap_xml(&graph))?;
    fs::write(out_dir.join("atom.xml"), atom_stub(&graph))?;
    fs::write(out_dir.join("search_index.json"), search_index_json(&graph))?;

    Ok(SiteBuild {
        graph,
        pages_written: pages,
    })
}

/// Port Zola `templates/shortcodes/download_cards.html` (CalVer GitHub matcher + survey).
fn render_download_cards() -> String {
    const BRIDGE: &str = r#"<style id="dl-token-bridge">
/* Maps the download survey's own variable names onto the site tokens. */
.wide-page .download-page {
  --bg-0: var(--canvas);
  --bg-1: var(--surface);
  --bg-2: var(--surface-2);
  --text-0: var(--ink);
  --text-1: var(--ink);
  --text-2: var(--ink-muted);
  --primary-color: var(--link);
  --border-color: var(--line);
  --dl-r: var(--r-3);
  --dl-r-in: var(--r-2);
  --dl-r-ctrl: var(--r-2);
  --dl-r-item: var(--r-1);
  --dl-r-icon: var(--r-2);
  max-width: 1000px;
}
.download-page code { font-family: var(--font-mono); font-size: 0.9em; }
.download-page * {
  text-shadow: none !important;
}
.download-page .dl-survey-card { background: var(--surface); }
.download-page .dl-survey-eyebrow { color: var(--link); }
.download-page .dl-survey-skip,
.download-page .dl-btn-secondary {
  color: var(--ink);
  background: var(--surface-2);
}
.download-page .dl-survey-continue,
.download-page .dl-btn:not(.dl-btn-secondary):not(.dl-btn-ghost) {
  background: var(--terracotta);
  color: var(--on-accent) !important;
  border-color: var(--terracotta);
}
/* The Package Manager and skip dialogs are plain overlays. Without this
   they would render as page body text. */
.search-modal {
  display: none !important;
  position: fixed;
  inset: 0;
  z-index: 1000;
  background: color-mix(in srgb, var(--canvas-deep) 78%, transparent);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
  padding: 1rem;
  overflow: auto;
}
.search-modal[hidden] { display: none !important; }
.search-modal:not([hidden])[style*="display: block"],
.search-modal:not([hidden])[style*="display:block"] {
  display: block !important;
}
.feed-modal-content {
  position: relative;
  margin: 6vh auto;
  width: min(36rem, 100%);
  background: var(--surface);
  border: 1px solid var(--line-strong);
  border-radius: var(--r-3);
  box-shadow: var(--shadow);
  padding: 1.25rem;
  color: var(--ink);
}
.feed-modal-content h1 {
  margin: 0 0 0.75rem;
  font-size: 1.4rem;
}
.feed-modal-content p {
  margin: 0 0 0.85rem;
  color: var(--ink-muted);
  line-height: 1.5;
}
.feed-close-button {
  display: block;
  width: 100%;
  margin-top: 0.75rem;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-2);
  background: var(--surface-2);
  color: var(--ink);
  font: inherit;
  font-weight: 700;
  padding: 0.65rem 0.85rem;
  cursor: pointer;
}
</style>
"#;
    let path = Path::new("templates/shortcodes/download_cards.html");
    let raw = match fs::read_to_string(path) {
        Ok(s) => s,
        Err(_) => return include_str!("shortcodes/download.html").to_string(),
    };
    let mut out = raw;
    // Drop the three {% set %} lines at the top.
    for line in [
        "{% set kofi_url = config.extra.kofi_url | default(value=\"https://ko-fi.com/aspauldingcode\") %}",
        "{% set sponsors_user = config.extra.github_sponsors_user | default(value=\"aspauldingcode\") %}",
        "{% set survey_endpoint = config.extra.survey_endpoint | default(value=\"https://wawona-beta-survey.vercel.app/api/survey\") %}",
    ] {
        out = out.replace(line, "");
    }
    out = out
        .replace("{{ kofi_url }}", "https://ko-fi.com/aspauldingcode")
        .replace("{{ sponsors_user }}", "aspauldingcode")
        .replace(
            "{{ survey_endpoint }}",
            "https://wawona-beta-survey.vercel.app/api/survey",
        )
        .replace(
            "{{ get_url(path='js/vendor/purify.min.js') }}",
            "/js/vendor/purify.min.js",
        )
        .replace(
            "{{ get_url(path='js/device-suggest.js') }}",
            "/js/device-suggest.js",
        );
    format!("{BRIDGE}{out}")
}

fn render_donate_form() -> String {
    const BRIDGE: &str = r#"<style id="dn-token-bridge">
/* Maps the donate form's own variable names onto the site tokens. */
.wide-page .donate-page {
  --bg-0: var(--canvas);
  --bg-1: var(--surface);
  --bg-2: var(--surface-2);
  --text-0: var(--ink);
  --text-1: var(--ink-muted);
  --text-2: var(--ink-muted);
  --primary-color: var(--link);
  --border-color: var(--line);
  --dn-r: var(--r-3);
  --dn-r-in: var(--r-2);
  max-width: 40rem;
}
.donate-page * {
  text-shadow: none !important;
}
.donate-page .dn-btn {
  background: var(--terracotta);
  color: var(--on-accent) !important;
  border: 2px solid var(--terracotta);
}
.donate-page .dn-btn-secondary {
  background: var(--surface-2);
  color: var(--ink) !important;
  border-color: var(--line-strong);
}
.donate-page .dn-choice {
  background: var(--surface-2);
  border: 1px solid var(--line);
  color: var(--ink);
}
</style>
"#;
    let path = Path::new("templates/shortcodes/donate_form.html");
    let raw = match fs::read_to_string(path) {
        Ok(s) => s,
        Err(_) => return include_str!("shortcodes/donate.html").to_string(),
    };
    let mut out = raw;
    for line in [
        "{% set kofi_url = config.extra.kofi_url | default(value=\"https://ko-fi.com/aspauldingcode\") %}",
        "{% set sponsors_user = config.extra.github_sponsors_user | default(value=\"aspauldingcode\") %}",
    ] {
        out = out.replace(line, "");
    }
    out = out
        .replace("{{ kofi_url }}", "https://ko-fi.com/aspauldingcode")
        .replace("{{ sponsors_user }}", "aspauldingcode");
    format!("{BRIDGE}{out}")
}

fn posts_listing_html(graph: &ContentGraph) -> String {
    let mut posts: Vec<_> = graph
        .nodes
        .iter()
        .filter(|n| n.path.starts_with("posts/") && !n.path.ends_with("_index.md"))
        .collect();
    posts.sort_by(|a, b| b.date.cmp(&a.date).then_with(|| a.title.cmp(&b.title)));
    if posts.is_empty() {
        return String::from("<p class=\"muted\">No posts yet.</p>\n");
    }
    let mut s = String::from("<ul class=\"post-list\" role=\"list\">\n");
    for p in posts {
        let when = p.date.as_deref().unwrap_or("");
        let date = if when.is_empty() {
            String::new()
        } else {
            format!("<time datetime=\"{when}\">{when}</time>")
        };
        let desc = if p.description.is_empty() {
            String::new()
        } else {
            format!("<span class=\"post-list-desc\">{}</span>", html_escape(&p.description))
        };
        s.push_str(&format!(
            "<li><a href=\"{}\"><strong>{}</strong>{}{desc}</a></li>\n",
            p.url,
            html_escape(&p.title),
            date,
        ));
    }
    s.push_str("</ul>\n");
    s
}

fn section_cards_html(graph: &ContentGraph, prefix: &str) -> String {
    let mut pages: Vec<_> = graph
        .nodes
        .iter()
        .filter(|n| n.path.starts_with(prefix) && !n.path.ends_with("_index.md"))
        .collect();
    pages.sort_by(|a, b| {
        a.weight
            .cmp(&b.weight)
            .then_with(|| a.title.to_lowercase().cmp(&b.title.to_lowercase()))
    });
    if pages.is_empty() {
        return String::new();
    }
    let mut s = String::from("<div class=\"docs-grid\">\n");
    for p in pages {
        let desc = if p.description.is_empty() {
            String::new()
        } else {
            format!("<span>{}</span>", html_escape(&p.description))
        };
        s.push_str(&format!(
            "<a class=\"docs-card\" href=\"{}\"><strong>{}</strong>{desc}</a>\n",
            p.url,
            html_escape(&p.title),
        ));
    }
    s.push_str("</div>\n");
    s
}

fn docs_hub_html(graph: &ContentGraph) -> String {
    let mut s = String::new();
    s.push_str("<h2 class=\"docs-section-title\">Guides</h2>\n");
    s.push_str(&section_cards_html(graph, "docs/user/"));
    s.push_str("<h2 class=\"docs-section-title\">For contributors</h2>\n");
    s.push_str("<p class=\"docs-note\">Deeper build, architecture, and protocol notes. Skip these unless you are hacking on Wawona itself.</p>\n");
    s.push_str(&section_cards_html(graph, "docs/contributor/"));
    s
}

fn shot_media_map(processed: &HashMap<String, ProcessedImage>) -> HashMap<String, ShotMedia> {
    processed
        .iter()
        .map(|(id, p)| {
            (
                id.clone(),
                ShotMedia {
                    lqip_url: Some(p.lqip_url.clone()),
                    srcset: Some(p.srcset.clone()),
                    fallback_url: Some(p.fallback_url.clone()),
                    aspect: Some(p.aspect.clone()),
                    width: Some(p.width),
                    height: Some(p.height),
                },
            )
        })
        .collect()
}

fn page_shell(title: &str, description: &str, url: &str, main: &str, home: bool) -> String {
    let layout = if home { "layout-home" } else { "layout-page" };
    // Inner pages get the ambient backdrop only. The landing page owns the
    // interactive stage.
    let body_attr = if home { "" } else { " data-stage=\"ambient\"" };
    let needs_mermaid = main.contains("language-mermaid") || main.contains("data-lang=\"mermaid\"");
    let mermaid = if needs_mermaid {
        include_str!("shortcodes/mermaid.js.html")
    } else {
        ""
    };
    let canonical = format!("https://wawona.io{}", if url.is_empty() { "/" } else { url });
    let desc = html_escape(description);
    let title_esc = html_escape(title);
    let title_tag = if title.eq_ignore_ascii_case("wawona") || title.trim().is_empty() {
        "Wawona, host Wayland for the screen in front of you".to_string()
    } else {
        format!("{title_esc} | Wawona")
    };
    let cur = |prefix: &str| {
        if url.starts_with(prefix) {
            " aria-current=\"page\""
        } else {
            ""
        }
    };
    let json_ld = format!(
        r#"{{"@context":"https://schema.org","@type":"SoftwareApplication","name":"Wawona","applicationCategory":"DeveloperApplication","operatingSystem":"macOS, iOS, iPadOS, visionOS, tvOS, watchOS, Android, Wear OS, AsteroidOS, Linux, Windows, Web","offers":{{"@type":"Offer","price":"0","priceCurrency":"USD"}},"license":"https://opensource.org/licenses/MIT","url":"{canonical}","description":"{desc}"}}"#
    );
    format!(
        r##"<!DOCTYPE html>
<html lang="en" class="{layout}">
<head>
<meta charset="utf-8"/>
<script>
(function () {{
  try {{
    var t = localStorage.getItem("wawona.theme") || "auto";
    if (t !== "dark" && t !== "light" && t !== "auto") t = "auto";
    document.documentElement.setAttribute("data-theme", t);
  }} catch (e) {{
    document.documentElement.setAttribute("data-theme", "auto");
  }}
}})();
</script>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<meta name="color-scheme" content="dark light"/>
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#010610"/>
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f4f9fe"/>
<meta name="description" content="{desc}"/>
<meta name="robots" content="index,follow,max-image-preview:large"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{title_esc}"/>
<meta name="twitter:description" content="{desc}"/>
<meta name="twitter:image" content="https://wawona.io/images/logo/Wawona-iOS-Default-1024x1024@1x.png"/>
<meta property="og:title" content="{title_esc}"/>
<meta property="og:description" content="{desc}"/>
<meta property="og:url" content="{canonical}"/>
<meta property="og:site_name" content="Wawona"/>
<meta property="og:locale" content="en_US"/>
<meta property="og:type" content="website"/>
<meta property="og:image" content="https://wawona.io/images/logo/Wawona-iOS-Default-1024x1024@1x.png"/>
<link rel="canonical" href="{canonical}"/>
<link rel="alternate" type="application/atom+xml" title="Wawona" href="/atom.xml"/>
<link rel="manifest" href="/site.webmanifest"/>
<link rel="icon" href="/favicon.png"/>
<link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
<link rel="preload" href="/fonts/fraunces-latin-var.woff2" as="font" type="font/woff2" crossorigin/>
<link rel="preload" href="/fonts/plus-jakarta-sans-latin-var.woff2" as="font" type="font/woff2" crossorigin/>
<title>{title_tag}</title>
<link rel="stylesheet" href="/css/site.css?v=bridge10"/>
<script type="application/ld+json">{json_ld}</script>
</head>
<body{body_attr}>
<canvas data-backdrop aria-hidden="true"></canvas>
<a class="skip" href="#main">Skip to content</a>
{banner}
<header class="bar">
  <a class="bar-brand" href="/" aria-label="Wawona home">
    <img src="/images/logo/Wawona-iOS-Default-1024x1024@1x.png" width="30" height="30" alt=""/>
    <span>Wawona</span>
  </a>
  <nav class="bar-nav" aria-label="Site">
    <a href="/docs/"{docs_cur}>Docs</a>
    <a href="/gallery/"{gallery_cur}>Gallery</a>
    <a href="/posts/"{posts_cur}>Posts</a>
    <a href="/faq/"{faq_cur}>FAQ</a>
    <a href="/download/"{download_cur}>Download</a>
    <a href="/donate/"{donate_cur}>Donate</a>
  </nav>
  <div class="bar-tools">
    <div class="seg" role="group" aria-label="Shader intensity (automatic)" data-shader-modes hidden>
      <button type="button" data-shader-mode="off" aria-pressed="false" tabindex="-1">off</button>
      <button type="button" data-shader-mode="soft" aria-pressed="false" tabindex="-1">soft</button>
      <button type="button" data-shader-mode="full" aria-pressed="true" tabindex="-1">full</button>
      <button type="button" data-shader-mode="damage" aria-pressed="false" tabindex="-1" aria-label="Show damage regions">damage</button>
    </div>
    <button type="button" class="bar-btn" data-theme-toggle aria-label="Switch theme" hidden>
      <svg class="i-sun" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3.6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 1.8v2.4M10 15.8v2.4M1.8 10h2.4M15.8 10h2.4M4.2 4.2l1.7 1.7M14.1 14.1l1.7 1.7M4.2 15.8l1.7-1.7M14.1 5.9l1.7-1.7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
      <svg class="i-moon" viewBox="0 0 20 20" aria-hidden="true"><path d="M16.2 12.3A6.9 6.9 0 0 1 7.7 3.8a6.9 6.9 0 1 0 8.5 8.5z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>
      <svg class="i-auto" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 2.8v14.4A7.2 7.2 0 0 0 10 2.8z" fill="currentColor"/></svg>
    </button>
    <button type="button" class="bar-btn" data-open-search aria-label="Search the site">
      <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.8" cy="8.8" r="5.3" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12.8 12.8l4.4 4.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>
      <span class="bar-btn-text">Search</span>
    </button>
  </div>
</header>
<main id="main">
{main}
</main>
<footer class="foot">
  <div class="foot-inner">
    <section aria-labelledby="foot-build">
      <h2 id="foot-build">Build it from source</h2>
      <div class="foot-term">
        <div class="foot-term-bar">zsh, in a Wawona checkout</div>
<pre tabindex="0"><code><span class="c"># Fetch the prebuilt dependency slices for the targets you want.</span>
<span class="p">$ </span>cargo xtask deps get macosx iphonesimulator android
<span class="c"># Build and launch the Mac app.</span>
<span class="p">$ </span>cargo xtask run macos
<span class="c"># On a Linux machine, package an AppImage instead.</span>
<span class="p">$ </span>cargo xtask package appimage</code></pre>
      </div>
    </section>
    <nav class="foot-links" aria-label="Footer">
      <div>
        <h3>Read</h3>
        <ul>
          <li><a href="/docs/user/getting-started/">Quickstart</a></li>
          <li><a href="/docs/contributor/architecture/">Architecture</a></li>
          <li><a href="/docs/contributor/compilation/">Compilation guide</a></li>
          <li><a href="/faq/">Questions and answers</a></li>
          <li><a href="/atom.xml">Atom feed</a></li>
        </ul>
      </div>
      <div>
        <h3>Join</h3>
        <ul>
          <li><a href="https://github.com/Wawona/Wawona">Wawona on GitHub</a></li>
          <li><a href="https://github.com/Wawona/iLand">iLand on GitHub</a></li>
          <li><a href="https://discord.gg/wHVSV52uw5">Discord</a></li>
          <li><a href="/donate/">Donate</a></li>
        </ul>
      </div>
    </nav>
  </div>
  <div class="foot-credit">
    <p>Wawona is written by <a href="https://github.com/aspauldingcode">Alex Spaulding</a> and the people who send patches to the <a href="https://github.com/Wawona">Wawona organization</a>. It builds on Smithay and on the Wayland protocols.</p>
    <p>Copyright (c) 2025 Alex Spaulding. The code is released under the MIT license.</p>
  </div>
  <div class="foot-grove" aria-hidden="true"></div>
</footer>
{search}
{mermaid}
<script type="module">import init from "/wasm/wawona_stage.js?v=bridge10"; init("/wasm/wawona_stage_bg.wasm?v=bridge10").catch(function (e) {{ console.warn("Wawona stage did not start. The page still works without it.", e); }});</script>
</body>
</html>
"##,
        layout = layout,
        body_attr = body_attr,
        desc = desc,
        title_esc = title_esc,
        title_tag = title_tag,
        canonical = canonical,
        json_ld = json_ld,
        main = main,
        banner = donation_banner_html(),
        search = include_str!("shortcodes/search.js.html"),
        mermaid = mermaid,
        posts_cur = cur("/posts"),
        docs_cur = cur("/docs"),
        faq_cur = cur("/faq"),
        gallery_cur = cur("/gallery"),
        download_cur = cur("/download"),
        donate_cur = cur("/donate"),
    )
}

fn donation_banner_html() -> String {
    let goal: f64 = 50_000.0;
    let raised = fs::read_to_string("data/donation.json")
        .ok()
        .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
        .and_then(|v| v.get("raised_usd").and_then(|x| x.as_f64()))
        .unwrap_or(0.0)
        .clamp(0.0, goal);
    let pct = if goal > 0.0 {
        ((raised * 100.0) / goal * 10.0).round() / 10.0
    } else {
        0.0
    };
    let left = goal - raised;
    format!(
        r##"<aside id="donationBanner" class="donate-banner" data-raised="{raised}" data-goal="{goal}">
  <div class="donate-banner-copy">
    <p class="donate-banner-lead">Donate to Alex Spaulding to keep Wawona in development.</p>
    <p class="donate-banner-goal">
      <span class="donate-banner-goal-raised">${raised:.0} of ${goal:.0} raised</span>
      <span class="donate-banner-goal-left">${left:.0} to go</span>
    </p>
  </div>
  <div class="donate-banner-actions">
    <a class="donate-banner-go" href="/donate/">Donate</a>
    <button type="button" class="donate-banner-dismiss" data-donate-dismiss>Not now</button>
  </div>
  <div class="donate-banner-progress" role="progressbar" aria-label="Donation goal"
    aria-valuemin="0" aria-valuemax="{goal:.0}" aria-valuenow="{raised:.0}">
    <span class="donate-banner-progress-fill" style="width: {pct}%"></span>
  </div>
</aside>
<script>
(function(){{
  var KEY='wawonaDonateBannerDismissed';
  var banner=document.getElementById('donationBanner');
  if(!banner) return;
  try {{ if(localStorage.getItem(KEY)==='1') banner.hidden=true; }} catch(e) {{}}
  var btn=banner.querySelector('[data-donate-dismiss]');
  if(btn) btn.addEventListener('click', function(){{
    banner.hidden=true;
    try {{ localStorage.setItem(KEY,'1'); }} catch(e) {{}}
  }});
}})();
</script>
"##
    )
}

/// Move FAQ share `<button>` out of `<summary>` to satisfy nested-interactive.
fn fix_faq_nested_interactive(html: &str) -> String {
    let mut out = String::with_capacity(html.len() + 64);
    let mut rest = html;
    while let Some(start) = rest.find("<details") {
        out.push_str(&rest[..start]);
        let after = &rest[start..];
        let Some(end_rel) = after.find("</details>") else {
            out.push_str(after);
            return out;
        };
        let block_end = end_rel + "</details>".len();
        let block = &after[..block_end];
        rest = &after[block_end..];

        let id = block
            .find("id=\"")
            .and_then(|i| {
                let s = &block[i + 4..];
                s.find('"').map(|e| &s[..e])
            })
            .unwrap_or("");

        if let (Some(sum_s), Some(btn_s)) = (block.find("<summary>"), block.find("<button")) {
            if let Some(btn_e_rel) = block[btn_s..].find("</button>") {
                let btn_e = btn_s + btn_e_rel + "</button>".len();
                if btn_s > sum_s && btn_e < block.find("</summary>").unwrap_or(0) {
                    let button = &block[btn_s..btn_e];
                    let without_btn = format!("{}{}", &block[..btn_s], &block[btn_e..]);
                    // Trim orphan whitespace left in summary.
                    let without_btn = without_btn.replace("<summary>\n    ", "<summary>");
                    out.push_str(&format!(
                        "<div class=\"faq-block\" data-faq-wrap=\"{id}\">{button}{without_btn}</div>"
                    ));
                    continue;
                }
            }
        }
        out.push_str(block);
    }
    out.push_str(rest);
    out
}

fn gallery_index_html(
    gallery: &GalleryFile,
    processed: &HashMap<String, ProcessedImage>,
) -> String {
    let mut s = String::from("<div class=\"gallery-grid\">\n");
    for (id, e) in &gallery.entries {
        let detail = e
            .permalink
            .clone()
            .unwrap_or_else(|| format!("/gallery/{id}/"));
        let title = e.title.as_deref().unwrap_or(id);
        let alt = e.alt.as_deref().unwrap_or(title);
        let full = e
            .local_image
            .clone()
            .or_else(|| processed.get(id).map(|p| p.fallback_url.clone()))
            .unwrap_or_else(|| detail.clone());
        let media = if let Some(p) = processed.get(id) {
            optimized_picture_html(p, alt, false)
        } else {
            let src = e.local_image.as_deref().unwrap_or("");
            format!(r##"<img src="{src}" alt="{alt}" loading="lazy" decoding="async"/>"##)
        };
        s.push_str(&format!(
            r##"<a class="gallery-card" href="{full}" data-lightbox="gallery" data-alt="{alt}" data-detail="{detail}">
  {media}
  <span>{title}</span>
</a>
"##,
            full = html_escape(&full),
            alt = html_escape(alt),
            detail = html_escape(&detail),
            title = html_escape(title),
            media = media,
        ));
    }
    s.push_str("</div>\n");
    s
}

fn html_escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('\"', "&quot;")
}

fn sitemap_xml(graph: &ContentGraph) -> String {
    let mut s = String::from(
        r#"<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">"#,
    );
    for n in &graph.nodes {
        s.push_str(&format!(
            "<url><loc>https://wawona.io{}</loc></url>",
            n.url
        ));
    }
    s.push_str("</urlset>");
    s
}

fn search_index_json(graph: &ContentGraph) -> String {
    let rows: Vec<_> = graph
        .nodes
        .iter()
        .map(|n| {
            serde_json::json!({
                "title": n.title,
                "description": n.description,
                "url": n.url,
                "path": n.path,
            })
        })
        .collect();
    serde_json::to_string_pretty(&rows).unwrap_or_else(|_| "[]".into())
}

fn atom_stub(graph: &ContentGraph) -> String {
    let mut posts: Vec<_> = graph
        .nodes
        .iter()
        .filter(|n| n.path.starts_with("posts/") && !n.path.ends_with("_index.md"))
        .collect();
    posts.sort_by(|a, b| b.date.cmp(&a.date));
    let updated = posts
        .iter()
        .find_map(|p| p.date.as_deref())
        .unwrap_or("2026-12-07T00:00:00Z");
    let mut s = format!(
        r#"<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Wawona</title><link href="https://wawona.io/" rel="alternate"/><link href="https://wawona.io/atom.xml" rel="self"/><id>https://wawona.io/</id><updated>{updated}</updated>"#
    );
    for p in posts {
        let when = p.date.as_deref().unwrap_or(updated);
        s.push_str(&format!(
            "<entry><title>{}</title><link href=\"https://wawona.io{}\"/><id>https://wawona.io{}</id><updated>{when}</updated><summary>{}</summary></entry>",
            html_escape(&p.title),
            p.url,
            p.url,
            html_escape(&p.description),
        ));
    }
    s.push_str("</feed>");
    s
}
