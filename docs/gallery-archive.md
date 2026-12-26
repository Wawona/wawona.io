# Reviewed gallery archive

Wawona/Wawona owns the reviewed archive: `docs/gallery/manifest-v1.json` and content-addressed PNG assets. This site stores only generated JPEG derivatives, gallery pages and a compact public index. Its existing gallery remains intact.

Discord ingestion and consent review happen outside the public site. Never put a Discord token, source message ID, raw caption, attachment URL, private review record, or test image here.

## Activate a reviewed source

The checked-in lock is empty until an authorized source exists. A fresh checkout currently builds the existing gallery without fetching Discord or any archive. Before enabling the archive:

1. Inspect the source manifest and approved images at the exact Wawona commit. Record the commit and SHA-256 of the manifest in `data/gallery-archive-lock.json`, under `source` with keys `repo`, `commit`, and `manifest_sha256`. The repository must be `Wawona/Wawona`.
2. With a canonical Git checkout containing that commit, use the pinned Pillow 13.0.0 wheel and run:

   ```sh
   python3 scripts/sync-gallery-archive.py --source-dir /path/to/Wawona --apply
   python3 scripts/sync-gallery-archive.py --source-dir /path/to/Wawona
   zola build
   ```

   The importer reads immutable Git blobs, not local modified files. It validates source consent, paths, metadata, dimensions, file size and hashes before generating any site input. It also regenerates the existing gallery catalog.
3. Review and commit the generated `archive-<sha256>.md` and JPEG files, `data/gallery.toml`, lock, ownership state, and `static/data/gallery-archive-v1.json` together in a focused site pull request. Do not manually edit generated records. Verify the actual rendered gallery on all three engines. Refresh the documentation grader baseline only for reviewed new pages, if needed.

CI checks the pinned canonical source with a partial Git fetch and compares the current archive with the PR base. Deployment repeats source verification before building. Source fetch failure stops deployment instead of replacing the site with an empty archive. No moving branch is consulted at build time.

The public export intentionally omits source keys, consent references, and tombstone reasons; those are not required to browse the images. The detail page distinguishes original creation (unknown when not established), first source posting, first import, source edit, metadata update and verification. Gallery links are content-addressed and remain stable across metadata revisions. Device, platform and feature discovery uses native links without a JavaScript dependency. An image alone is not protocol support proof.

## Removal

A previous entry may disappear only through a reviewed canonical tombstone with an advancing revision. `--apply` removes only the owned generated JPEG and page, not existing gallery pages. A tombstoned ID cannot be resurrected silently. A clean build then contains no generated page, derivative or index entry for it. If already-public Git history contains sensitive media, removing it from the current tree and deployment is not the same as erasing history or cached copies; handle that separately with explicit owner approval.

## Verification and limits

```sh
python3 scripts/test-gallery-archive.py --zola "$(command -v zola)" --engine chromium
```

The test uses an isolated synthetic archive. The workflow runs Chromium, Firefox and WebKit, with matched mobile and desktop cases, keyboard navigation, no-JavaScript paths, duplicate and malformed records, pinned blob integrity, idempotence and deletion checks. Synthetic images and resulting pages never enter the production build.

Large historical collections still need a measured pagination and decode/transfer checkpoint before bulk publication. The initial import is disabled. No Discord connection or live backfill is claimed by this change.

The reviewed image derivative keeps the original approved dimensions, with metadata removed. The gallery uses native lazy responsive thumbnails (no per-card placeholder requests); zoom opens the full derivative and retains the bounded high-quality detail renderer. Image details and no-script links use stable archive URLs.
