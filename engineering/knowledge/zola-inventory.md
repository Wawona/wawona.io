# Zola inventory (baseline)

Full scout: agent A08. Condensed here for shared KB. Branch: `engineering/autonomous-rebuild`.

## Routes (must preserve)

| Path | Source |
|------|--------|
| `/` | `content/_index.md` → homepage.html |
| `/posts/`, `/posts/introducing-wawona/` | posts |
| `/docs/`, `/docs/user/*`, `/docs/contributor/*` | docs (+ aliases for legacy `/docs/<topic>`) |
| `/faq/` | faq_section.html |
| `/gallery/`, `/gallery/<entry>/` | gallery + screenshot shortcode |
| `/download/`, aliases `/downloads/` | download_cards shortcode + survey |
| `/donate/`, `/donate/thanks/` | donate form |
| `/atom.xml`, `/rss.xml`, posts feeds | generate_feeds |
| `/sitemap.xml` | Zola build |
| `/search_index.en.js` | elasticlunr |
| 404 | apollo 404 + not-found-cube.js |

## Migration-critical behaviors

1. URL aliases (docs + downloads)
2. `data/gallery.toml` + `scripts/check-gallery-refs.py`
3. `resize_image` / processed_images
4. Survey POST → `survey_endpoint` + device catalogs + localStorage unlock
5. `data/donation.json` banner + Sponsors/Ko-fi
6. GitHub Releases download matching (CalVer)
7. Search index + FZF modal
8. SPA client router in apollo `base.html` (or deliberate full-page replacement)
9. Homepage scripts (release fetch, cinematic)
10. `sync-protocol-status.sh`
11. Theme toggle
12. Mermaid on contributor DAG
13. Deploy: `master` + donation fetch before zola build

## Content count

~61 markdown files under `content/`. Taxonomies: tags configured, unused.

## Interactive

Survey, donate, gallery lightbox, search, theme toggle, SPA nav, 404 cube, hints, mermaid.
