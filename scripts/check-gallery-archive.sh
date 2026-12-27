#!/usr/bin/env bash
# Materialize verified JPEGs from the immutable public source, never Discord.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin="${PYTHON_BIN:-python3}"
pin="$("$python_bin" scripts/sync-gallery-archive.py --print-pin)"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
args=()
if [[ -n "${GALLERY_BASE_SHA:-}" ]]; then
  # The base SHA is a GitHub-provided commit, never a Discord value.
  [[ "$GALLERY_BASE_SHA" =~ ^[a-f0-9]{40}$ ]]
  if git cat-file -e "$GALLERY_BASE_SHA:data/gallery-archive-state.json" 2>/dev/null; then
    mkdir -p "$tmp/base/static/data" "$tmp/base/data"
    git show "$GALLERY_BASE_SHA:static/data/gallery-archive-v1.json" > "$tmp/base/static/data/gallery-archive-v1.json"
    git show "$GALLERY_BASE_SHA:data/gallery-archive-state.json" > "$tmp/base/data/gallery-archive-state.json"
    args+=(--previous-site "$tmp/base")
  fi
fi
if [[ -n "$pin" ]]; then
  if [[ -z "${PYTHON_BIN:-}" ]]; then
    if ! "$python_bin" -c 'from PIL import __version__; assert __version__ == "13.0.0"' 2>/dev/null; then
      python3 -m venv "$tmp/venv"
      "$tmp/venv/bin/pip" install Pillow==13.0.0
      python_bin="$tmp/venv/bin/python"
    fi
  fi
  if [[ -n "${GALLERY_SOURCE_DIR:-}" ]]; then
    GIT_NO_LAZY_FETCH=1 "$python_bin" scripts/sync-gallery-archive.py --materialize \
      --source-dir "$GALLERY_SOURCE_DIR" "${args[@]}"
    exit
  fi
  # Partial fetch of the exact approved revision only; never follow a mutable
  # branch or use a Discord credential. Blob hashes gate every derivative.
  git init -q "$tmp/source"
  git -C "$tmp/source" remote add origin https://github.com/Wawona/Wawona.git
  git -C "$tmp/source" config remote.origin.promisor true
  git -C "$tmp/source" config remote.origin.partialclonefilter blob:none
  git -C "$tmp/source" fetch --depth=1 --filter=blob:none origin "$pin"
  args+=(--source-dir "$tmp/source" --fetch-assets)
fi
"$python_bin" scripts/sync-gallery-archive.py --materialize "${args[@]}"
