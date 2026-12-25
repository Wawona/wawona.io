# Platform support evidence

The public atlas is at `/support/`; the full 158-interface table is at
`/support/protocols/`. Both are static Zola pages. The overview does not load
the larger protocol table or fetch GitHub at runtime. No client-side code is
needed for the map, table or details.

`data/platform-support.json` is a reviewed snapshot, not release metadata or
a generated test report. Scope and shared protocol catalog come from the
immutable Wawona revision listed in `scope_sha`. `claims` holds per-target
product and capability results. `protocol_claims` holds only explicitly
evidenced interface behavior. The registry catalog's classification is
separate from per-target evidence; a global being registered never turns
a target green. Every absent claim displays Unknown.

## Update when a result changes

1. Read the actual CI run or immutable committed artifact and note what
   command, host, revision and behavior were tested. A compile, launch,
   screenshot, interaction or real client-frame gate cannot substitute for
   another. Never infer a hardware GPU path from a CPU upload.
2. Add or update the relevant source in `sources` with an exact SHA, path,
   PR number, and a short explanation of its scope. Add a precise claim
   referencing that source; use Partial, Blocked, Not run, or Unknown when
   appropriate. Unknown is implicit. Vehicle template-only targets use Not applicable for direct compositor protocols, with the scope citation. A passed claim must not be broader
   than the demonstrated behavior.
3. If the target list or protocol registry changes, update the reviewed
   scope and registry SHA together, and review the platform grouping and
   all claims. For new screenshot artifacts, record the upstream path,
   original SHA-256, dimensions and gallery ID. Keep screenshots as
   locally optimized JPEGs, with a link to their unmodified upstream
   original. Do not use screenshot evidence as protocol proof.
4. Update `as_of` only when the evidence is actually re-reviewed. Run:

   ```sh
   python3 scripts/sync-platform-support.py --verify-upstream
   # To regenerate the pinned scope, registry, and images (requires Pillow):
   python3 scripts/sync-platform-support.py --sync
   python3 scripts/check-gallery-refs.py
   python3 scripts/sync-platform-support.py
   zola build
   python3 scripts/test-platform-support.py public
   ```

The sync command deliberately does not advance hashes, PR revisions,
claims or timestamps. That requires a review. CI builds from committed
data without network requests to evidence sources or a privileged token.
The source SHA identifies the exact evidence text in a PR, not a claim
that all older tests in that text ran on the current PR head.
