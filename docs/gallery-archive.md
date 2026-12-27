# Reviewed gallery archive

Wawona/Wawona owns the reviewed archive: `docs/gallery/manifest-v1.json` and content-addressed PNG assets. This site stores deterministic text receipts: gallery pages, catalog, public index, and ownership state. The checked-in source lock pins the canonical archive; verified JPEG derivatives are generated before every build and are not tracked in site Git. Its existing gallery remains intact.

Discord ingestion and consent review happen outside the public site. Never put a Discord token, source message ID, raw caption, attachment URL, private review record, or test image here.

## Activate a reviewed source

A null lock means no archive is published. A non-null lock references one immutable, reviewed source. Before enabling or updating the archive:

1. Inspect the source manifest and approved images at the exact Wawona commit. Record the commit and SHA-256 of the manifest in `data/gallery-archive-lock.json`, under `source` with keys `repo`, `commit`, and `manifest_sha256`. The repository must be `Wawona/Wawona`.
2. With a canonical Git checkout containing that commit, use the pinned Pillow 13.0.0 wheel and run:

   ```sh
   python3 scripts/sync-gallery-archive.py --source-dir /path/to/Wawona --apply
   python3 scripts/sync-gallery-archive.py --source-dir /path/to/Wawona
   zola build
   ```

   The importer reads immutable Git blobs, not local modified files. It validates source consent, paths, metadata, dimensions, file size and hashes before generating any site input. It also regenerates the existing gallery catalog.
3. Review and commit the generated `archive-<sha256>.md` text files, `data/gallery.toml`, lock, ownership state, and `static/data/gallery-archive-v1.json` together in a focused site pull request. Do not commit JPEG binaries; their expected digest and dimensions are in the reviewed export. Do not manually edit generated records. Verify the actual rendered gallery on all three engines. Refresh the documentation grader baseline only for reviewed new pages, if needed.

Before Zola build or serve, run:

```sh
bash scripts/check-gallery-archive.sh
zola build
```

The same pre-build script is used by CI and GitHub Pages. It checks the immutable canonical manifest, fetches only its approved asset blobs, regenerates expected bytes with Pillow 13.0.0, and compares every text receipt. It writes only missing owned JPEGs, rejects a corrupted cache or an unowned path, and purges only full-image cache files matching canonical tombstones, and clears owned generated archive thumbnail cache so Zola renders it afresh. Legacy images are not touched. Build failure stops deployment instead of replacing the gallery with an empty archive. For a verified offline cache of the canonical Git objects, set `GALLERY_SOURCE_DIR=/path/to/Wawona`; provide Pillow 13.0.0 in the selected Python environment. No moving branch, Discord credential, or remote runtime image dependency is used. Bare Zola in a fresh non-null checkout fails until the JPEGs are verified and materialized.

The public export intentionally omits source keys, consent references, and tombstone reasons; those are not required to browse the images. The detail page distinguishes original creation (unknown when not established), first source posting, first import, source edit, metadata update and verification. Gallery links are content-addressed and remain stable across metadata revisions. Device, platform and feature discovery uses native links without a JavaScript dependency. An image alone is not protocol support proof. Historical archive detail pages retain public SEO, sitemap and direct links but stay out of the global documentation search index; gallery titles, descriptions and native facets remain on the gallery, and the reviewed JSON export provides machine-readable discovery.

## Removal

A previous entry may disappear only through a reviewed canonical tombstone with an advancing revision. `--apply` removes only the owned generated JPEG and page, not existing gallery pages. A tombstoned ID cannot be resurrected silently. A clean build then contains no generated page, derivative or index entry for it. If already-public Git history contains sensitive media, removing it from the current tree and deployment is not the same as erasing history or cached copies; handle that separately with explicit owner approval.

## Verification and limits

```sh
python3 scripts/test-gallery-archive.py --zola "$(command -v zola)" --engine chromium
```

The test uses an isolated synthetic archive. The workflow runs Chromium, Firefox and WebKit, with matched mobile and desktop cases, keyboard navigation, no-JavaScript paths, duplicate and malformed records, pinned blob integrity, idempotence and deletion checks. Synthetic images and resulting pages never enter the production build.

Large historical collections still need a measured pagination and decode/transfer checkpoint before bulk publication. The reviewed initial import is pinned to the approved canonical source. Continued ingestion/review is handled outside this site.

The reviewed image derivative keeps the original approved dimensions, with metadata removed. The gallery uses native lazy responsive thumbnails (no per-card placeholder requests); zoom opens the full derivative and retains the bounded high-quality detail renderer. Image details and no-script links use stable archive URLs.
