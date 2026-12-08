//! Scan Zola-shaped `content/` into a site graph and render markdown bodies.

use anyhow::{bail, Context, Result};
use pulldown_cmark::{html, CowStr, Event, Options, Parser, Tag, TagEnd};
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;
use walkdir::WalkDir;

#[derive(Debug, Clone, Serialize)]
pub struct ContentNode {
    pub path: String,
    pub url: String,
    pub kind: String,
    pub title: String,
    pub description: String,
    pub template: Option<String>,
    pub date: Option<String>,
    pub weight: i64,
    pub aliases: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Default)]
pub struct ContentGraph {
    pub nodes: Vec<ContentNode>,
}

#[derive(Debug, Clone, Serialize)]
pub struct RenderedPage {
    pub node: ContentNode,
    pub body_html: String,
}

#[derive(Debug, Default, Deserialize)]
struct FrontMatter {
    title: Option<String>,
    description: Option<String>,
    template: Option<String>,
    date: Option<toml::value::Datetime>,
    weight: Option<i64>,
    aliases: Option<Vec<String>>,
    #[serde(default)]
    extra: toml::Table,
}

pub fn scan_content(root: &Path) -> Result<ContentGraph> {
    let mut graph = ContentGraph::default();
    for entry in WalkDir::new(root).into_iter().filter_map(|e| e.ok()) {
        let path = entry.path();
        if path.extension().and_then(|s| s.to_str()) != Some("md") {
            continue;
        }
        let rel = path
            .strip_prefix(root)
            .unwrap_or(path)
            .to_string_lossy()
            .replace('\\', "/");
        let raw = fs::read_to_string(path).with_context(|| format!("read {}", path.display()))?;
        let (fm, _) = split_front_matter(&raw)?;
        let url = md_to_url(&rel);
        let kind = if rel.ends_with("_index.md") {
            "section"
        } else {
            "page"
        };
        graph.nodes.push(ContentNode {
            path: rel,
            url,
            kind: kind.into(),
            title: fm.title.unwrap_or_else(|| "Wawona".into()),
            description: fm.description.unwrap_or_default(),
            template: fm.template,
            date: fm.date.map(|d| d.to_string()),
            weight: fm.weight.unwrap_or(0),
            aliases: fm.aliases.unwrap_or_default(),
        });
        let _ = fm.extra;
    }
    graph.nodes.sort_by(|a, b| a.url.cmp(&b.url));
    Ok(graph)
}

pub fn render_markdown_file(path: &Path) -> Result<RenderedPage> {
    let raw = fs::read_to_string(path)?;
    let (fm, body) = split_front_matter(&raw)?;
    let rel = path
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_default();
    // Caller should pass content-root-relative path via metadata; for API we rebuild lightly.
    let body_html = md_to_html(&body);
    Ok(RenderedPage {
        node: ContentNode {
            path: rel,
            url: String::new(),
            kind: "page".into(),
            title: fm.title.unwrap_or_else(|| "Wawona".into()),
            description: fm.description.unwrap_or_default(),
            template: fm.template,
            date: fm.date.map(|d| d.to_string()),
            weight: fm.weight.unwrap_or(0),
            aliases: fm.aliases.unwrap_or_default(),
        },
        body_html,
    })
}

pub fn render_from_root(content_root: &Path, rel: &str) -> Result<RenderedPage> {
    let path = content_root.join(rel);
    let raw = fs::read_to_string(&path).with_context(|| format!("read {}", path.display()))?;
    let (fm, body) = split_front_matter(&raw)?;
    // Shortcodes expand first. Stripping the leftover Tera directives first
    // would delete the `{% mermaid() %}` block markers and leave the diagram
    // source behind as a paragraph.
    let body = strip_tera_directives(&expand_shortcodes_before_md(&body));
    let mut page = RenderedPage {
        node: ContentNode {
            path: rel.into(),
            url: md_to_url(rel),
            kind: if rel.ends_with("_index.md") {
                "section".into()
            } else {
                "page".into()
            },
            title: fm.title.unwrap_or_else(|| "Wawona".into()),
            description: fm.description.unwrap_or_default(),
            template: fm.template,
            date: fm.date.map(|d| d.to_string()),
            weight: fm.weight.unwrap_or(0),
            aliases: fm.aliases.unwrap_or_default(),
        },
        body_html: md_to_html(&body),
    };
    // pulldown may wrap HTML comments in <p>; normalize.
    page.body_html = page
        .body_html
        .replace(
            "<p><!--SHORTCODE:download_cards--></p>",
            "<!--SHORTCODE:download_cards-->",
        )
        .replace(
            "<p><!--SHORTCODE:donate_form--></p>",
            "<!--SHORTCODE:donate_form-->",
        );
    Ok(page)
}

fn strip_tera_directives(md: &str) -> String {
    let mut out = String::with_capacity(md.len());
    let mut rest = md;
    while let Some(start) = rest.find("{%") {
        out.push_str(&rest[..start]);
        let after = &rest[start + 2..];
        if let Some(end) = after.find("%}") {
            rest = &after[end + 2..];
            if rest.starts_with('\n') {
                rest = &rest[1..];
            }
        } else {
            out.push_str("{%");
            rest = after;
            break;
        }
    }
    out.push_str(rest);
    out
}

fn expand_shortcodes_before_md(md: &str) -> String {
    let mut out = md
        .replace("{{ download_cards() }}", "<!--SHORTCODE:download_cards-->")
        .replace("{{ donate_form() }}", "<!--SHORTCODE:donate_form-->");
    // {% mermaid() %} … {% end %} → fenced mermaid for HTML pass
    while let Some(start) = out.find("{% mermaid() %}") {
        let after = start + "{% mermaid() %}".len();
        if let Some(end_rel) = out[after..].find("{% end %}") {
            let body = out[after..after + end_rel].trim();
            let close = after + end_rel + "{% end %}".len();
            let replacement = format!("\n```mermaid\n{body}\n```\n");
            out = format!("{}{}{}", &out[..start], replacement, &out[close..]);
        } else {
            break;
        }
    }
    // {{ screenshot(id="linux") }} → HTML comment marker with id
    let re_needles = ["{{ screenshot(id=\"", "{{screenshot(id=\""];
    for needle in re_needles {
        while let Some(start) = out.find(needle) {
            let after = start + needle.len();
            if let Some(endq) = out[after..].find('"') {
                let id = &out[after..after + endq];
                let rest = &out[after + endq..];
                let close = rest.find("}}").map(|i| after + endq + i + 2).unwrap_or(out.len());
                let replacement = format!("<!--SHORTCODE:screenshot:{id}-->");
                out = format!("{}{}{}", &out[..start], replacement, &out[close..]);
            } else {
                break;
            }
        }
    }
    out
}

#[derive(Debug, Clone, Default, Deserialize)]
pub struct GalleryFile {
    #[serde(default)]
    pub entries: std::collections::BTreeMap<String, GalleryEntry>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct GalleryEntry {
    pub title: Option<String>,
    pub description: Option<String>,
    pub local_image: Option<String>,
    pub alt: Option<String>,
    pub permalink: Option<String>,
}

pub fn load_gallery(path: &Path) -> Result<GalleryFile> {
    let raw = fs::read_to_string(path).with_context(|| format!("read {}", path.display()))?;
    toml::from_str(&raw).context("parse gallery.toml")
}

/// Optional build-time LQIP / srcset URLs (from website image processor).
#[derive(Debug, Clone, Default)]
pub struct ShotMedia {
    pub lqip_url: Option<String>,
    pub srcset: Option<String>,
    pub fallback_url: Option<String>,
    pub aspect: Option<String>,
    pub width: Option<u32>,
    pub height: Option<u32>,
}

pub fn screenshot_html(gallery: &GalleryFile, id: &str, media: Option<&ShotMedia>) -> String {
    let Some(e) = gallery.entries.get(id) else {
        return format!("<!-- missing gallery id: {id} -->");
    };
    let src = e.local_image.as_deref().unwrap_or("");
    let alt = e
        .alt
        .clone()
        .or_else(|| e.title.clone())
        .unwrap_or_else(|| id.to_string());
    let title = e.title.as_deref().unwrap_or(id);
    let full = media
        .and_then(|m| m.fallback_url.as_deref())
        .unwrap_or(src);
    let href = src;
    let img = if let Some(m) = media {
        if let (Some(lqip), Some(srcset), Some(fallback)) =
            (&m.lqip_url, &m.srcset, &m.fallback_url)
        {
            let aspect = m.aspect.as_deref().unwrap_or("16 / 9");
            let dims = match (m.width, m.height) {
                (Some(w), Some(h)) => format!(" width=\"{w}\" height=\"{h}\""),
                _ => String::new(),
            };
            format!(
                r##"<div class="next-image-wrapper" style="aspect-ratio: {aspect}; background-image: url('{lqip}');">
    <picture>
      <source type="image/jpeg" srcset="{srcset}" sizes="(max-width: 768px) 92vw, (max-width: 1100px) 45vw, 28rem"/>
      <img class="next-image-target" src="{fallback}" alt="{alt}"{dims} loading="lazy" decoding="async" onload="this.closest('.next-image-wrapper')?.classList.add('is-loaded')"/>
    </picture>
  </div>"##
            )
        } else {
            format!(r##"<img src="{full}" alt="{alt}" loading="lazy" decoding="async"/>"##)
        }
    } else {
        format!(r##"<img src="{full}" alt="{alt}" loading="lazy" decoding="async"/>"##)
    };
    format!(
        r##"<figure class="shot" data-gallery-id="{id}">
  <a href="{href}" class="shot-link" data-lightbox="gallery" data-alt="{alt}">
  {img}
  </a>
  <figcaption>{title}</figcaption>
</figure>
"##
    )
}

fn md_to_html(md: &str) -> String {
    let mut opts = Options::empty();
    opts.insert(Options::ENABLE_TABLES);
    opts.insert(Options::ENABLE_FOOTNOTES);
    opts.insert(Options::ENABLE_STRIKETHROUGH);
    opts.insert(Options::ENABLE_TASKLISTS);
    opts.insert(Options::ENABLE_HEADING_ATTRIBUTES);
    let events = anchor_headings(Parser::new_ext(md, opts).map(resolve_internal_link).collect());
    let mut html_out = String::new();
    html::push_html(&mut html_out, events.into_iter());
    html_out
}

/// Turn a Zola content link (`@/docs/user/shell.md#files`) into the URL the
/// page is served at (`/docs/user/shell/#files`). Other links pass through.
fn resolve_internal_link(event: Event<'_>) -> Event<'_> {
    match event {
        Event::Start(Tag::Link {
            link_type,
            dest_url,
            title,
            id,
        }) => {
            let dest_url = match internal_link_url(&dest_url) {
                Some(url) => CowStr::from(url),
                None => dest_url,
            };
            Event::Start(Tag::Link {
                link_type,
                dest_url,
                title,
                id,
            })
        }
        other => other,
    }
}

fn internal_link_url(dest: &str) -> Option<String> {
    let rest = dest.strip_prefix("@/")?;
    let (path, fragment) = match rest.split_once('#') {
        Some((path, fragment)) => (path, Some(fragment)),
        None => (rest, None),
    };
    let mut url = md_to_url(path);
    if let Some(fragment) = fragment {
        url.push('#');
        url.push_str(fragment);
    }
    Some(url)
}

/// Give every heading without an explicit id a slug of its text, so that
/// `#fragment` links and deep links land on the heading. Repeated titles get
/// `-1`, `-2`, and so on, which matches what Zola generated for the old site.
fn anchor_headings(mut events: Vec<Event<'_>>) -> Vec<Event<'_>> {
    let mut used: std::collections::HashMap<String, usize> = std::collections::HashMap::new();
    for event in &events {
        if let Event::Start(Tag::Heading { id: Some(id), .. }) = event {
            used.insert(id.to_string(), 1);
        }
    }
    let mut i = 0;
    while i < events.len() {
        let needs_id = matches!(&events[i], Event::Start(Tag::Heading { id: None, .. }));
        if needs_id {
            let mut text = String::new();
            for event in &events[i + 1..] {
                match event {
                    Event::End(TagEnd::Heading(_)) => break,
                    Event::Text(t) | Event::Code(t) => text.push_str(t),
                    _ => {}
                }
            }
            let base = slugify(&text);
            if !base.is_empty() {
                let seen = used.entry(base.clone()).or_insert(0);
                let slug = if *seen == 0 {
                    base
                } else {
                    format!("{base}-{seen}")
                };
                *seen += 1;
                if let Event::Start(Tag::Heading { id, .. }) = &mut events[i] {
                    *id = Some(CowStr::from(slug));
                }
            }
        }
        i += 1;
    }
    events
}

/// Lowercase, keep letters and digits, and join the runs with single hyphens.
fn slugify(text: &str) -> String {
    let mut slug = String::with_capacity(text.len());
    let mut gap = false;
    for ch in text.chars() {
        if ch.is_alphanumeric() {
            if gap && !slug.is_empty() {
                slug.push('-');
            }
            gap = false;
            slug.extend(ch.to_lowercase());
        } else {
            gap = true;
        }
    }
    slug
}

fn split_front_matter(raw: &str) -> Result<(FrontMatter, String)> {
    let trimmed = raw.trim_start_matches('\u{feff}');
    if !trimmed.starts_with("+++") {
        return Ok((FrontMatter::default(), trimmed.to_string()));
    }
    let rest = &trimmed[3..];
    let Some(end) = rest.find("+++") else {
        bail!("unterminated TOML front matter");
    };
    let fm_src = rest[..end].trim();
    let body = rest[end + 3..].trim_start_matches(['\r', '\n']).to_string();
    let fm: FrontMatter = toml::from_str(fm_src).context("parse front matter")?;
    Ok((fm, body))
}

fn md_to_url(rel: &str) -> String {
    if rel == "_index.md" {
        return "/".into();
    }
    if let Some(dir) = rel.strip_suffix("/_index.md") {
        return format!("/{dir}/");
    }
    if let Some(stem) = rel.strip_suffix(".md") {
        return format!("/{stem}/");
    }
    format!("/{rel}")
}

pub fn write_manifest(graph: &ContentGraph, out: &Path) -> Result<()> {
    if let Some(parent) = out.parent() {
        fs::create_dir_all(parent)?;
    }
    fs::write(out, serde_json::to_string_pretty(graph).context("serialize")?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn internal_links_resolve_to_served_urls() {
        let html = md_to_html("[Shell](@/docs/user/shell.md) and [VM](@/docs/user/waypipe.md#tutorial-fedora-vm) and [Get it](@/download/_index.md)");
        assert!(html.contains(r#"href="/docs/user/shell/""#), "{html}");
        assert!(html.contains(r#"href="/docs/user/waypipe/#tutorial-fedora-vm""#), "{html}");
        assert!(html.contains(r#"href="/download/""#), "{html}");
        assert!(!html.contains("@/"), "{html}");
    }

    #[test]
    fn external_links_are_left_alone() {
        let html = md_to_html("[Wawona](https://github.com/Wawona/Wawona) and [top](#top)");
        assert!(html.contains(r#"href="https://github.com/Wawona/Wawona""#), "{html}");
        assert!(html.contains(r##"href="#top""##), "{html}");
    }

    #[test]
    fn headings_get_stable_slugs() {
        let html = md_to_html("## Tutorial: Fedora VM\n\n## Install and updates (helper + dylib)\n\n## Setup\n\n## Setup\n\n## Named {#mine}\n");
        assert!(html.contains(r#"<h2 id="tutorial-fedora-vm">"#), "{html}");
        assert!(html.contains(r#"<h2 id="install-and-updates-helper-dylib">"#), "{html}");
        assert!(html.contains(r#"<h2 id="setup">"#), "{html}");
        assert!(html.contains(r#"<h2 id="setup-1">"#), "{html}");
        assert!(html.contains(r#"<h2 id="mine">"#), "{html}");
    }

    #[test]
    fn mermaid_shortcode_becomes_a_fenced_block() {
        let md = "Before.\n\n{% mermaid() %}\nflowchart BT\n  a --> b\n{% end %}\n\nAfter.\n";
        let html = md_to_html(&strip_tera_directives(&expand_shortcodes_before_md(md)));
        assert!(html.contains(r#"<pre><code class="language-mermaid">"#), "{html}");
        assert!(html.contains("a --&gt; b"), "{html}");
        assert!(!html.contains("<p>flowchart"), "{html}");
        assert!(html.contains("<p>After.</p>"), "{html}");
    }
}
