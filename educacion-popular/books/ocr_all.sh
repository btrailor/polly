#!/usr/bin/env bash
# OCR every extracted page with the Spanish tessdata pack.
# Usage: ocr_all.sh <image-dir> <out-dir>
set -u
SRC="${1:?image dir}"
OUT="${2:?out dir}"
mkdir -p "$OUT"
run_one() {
  local f="$1"
  local base
  base="$(basename "$f" .jpg)"
  local out="$OUT/$base.txt"
  [ -s "$out" ] && return 0
  tesseract "$f" "$OUT/$base" -l spa 2>/dev/null
}
export -f run_one
export OUT
find "$SRC" -name "*.jpg" -print0 | xargs -0 -P 6 -I{} bash -c 'run_one "$@"' _ {}
echo "OCR_DONE $(ls -1 "$OUT" | wc -l) files"
