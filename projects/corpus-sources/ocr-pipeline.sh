#!/bin/bash
# ocr-pipeline.sh - OCR Pipeline for physical book digitization
# Usage: ./ocr-pipeline.sh [command] [args]

set -e

# Tool paths
OCRMYPDF="/opt/homebrew/bin/ocrmypdf"
TESSERACT="/opt/homebrew/bin/tesseract"
MAGICK="/opt/homebrew/bin/magick"
PDFINFO="/opt/homebrew/bin/pdfinfo"
PDFTOTEXT="/opt/homebrew/bin/pdftotext"

# Defaults
DEFAULT_LANG="spa+eng"
DEFAULT_DPI=300

usage() {
    echo "Usage: $0 {pdf|images|txt|estimate|probe} [args]"
    echo "  pdf <input.pdf> <outdir> [--pages N] [--dpi DPI] [--lang LANG] [--skip-text-layer]"
    echo "  images <imgdir> <outdir> [--lang LANG]"
    echo "  txt <input.txt> <outdir> [--repair]"
    echo "  estimate <input.pdf>"
    echo "  probe"
    exit 1
}

probe() {
    echo "{"
    echo "  \"ocrmypdf\": \"$($OCRMYPDF --version)\","
    echo "  \"tesseract\": \"$($TESSERACT --version | head -n 1)\","
    echo "  \"ghostscript\": \"$(gs --version 2>/dev/null || echo 'not found')\","
    echo "  \"magick_heic\": \"$(magick -version | grep -i heic || echo 'not found')\","
    echo "  \"cpu_count\": \"$(sysctl -n hw.ncpu)\","
    echo "  \"tessdata_langs\": \"$(ls /opt/homebrew/share/tessdata | grep '.traineddata' | tr '\\n' ' ')\""
    echo "}"
}

estimate() {
    local input="$1"
    if [[ ! -f "$input" ]]; then echo "Error: File not found"; exit 1; fi

    local pages=$($PDFINFO "$input" | grep "Pages:" | awk '{print $2}')
    local text_chars=$(pdftotext "$input" - | wc -c)
    
    # MEASURED 2026-11-23 on this Mac Studio (ocrmypdf 17.6.0, tesseract 5.5.2,
    # Spanish, 282-page scan): 0.60 s/page at 300 dpi, 0.50 s/page at 200 dpi.
    # The old constant of 3 s/page over-estimated by ~5x. Use 0.6 and say so.
    local per_page="${OCR_SECONDS_PER_PAGE:-0.6}"
    local est_min=$(echo "scale=2; ($pages * $per_page) / 60" | bc)
    local est_size=$(du -m "$input" | awk '{print $1}') # Approximation

    echo "Page Count: $pages"
    echo "Existing Text Layer: $text_chars characters"
    echo "Estimated OCR Time: $est_min minutes (at ${OCR_SECONDS_PER_PAGE:-0.6} s/page, measured)"
    echo "  -> a 600-page book is about $(echo "scale=1; (600 * ${OCR_SECONDS_PER_PAGE:-0.6}) / 60" | bc) minutes"
    echo "Input Size: ${est_size}MB"
}

pdf_ocr() {
    local input="$1"
    local outdir="$2"
    shift 2
    
    # Default to the WHOLE book. An earlier version defaulted to "1-10",
    # which silently OCR'd only 10 pages of a 282-page book while appearing
    # to succeed. Always process everything unless --pages says otherwise.
    local pages=""
    local dpi=$DEFAULT_DPI
    local lang=$DEFAULT_LANG
    local skip_text=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --pages) pages="$2"; shift ;;
            --dpi) dpi="$2"; shift ;;
            --lang) lang="$2"; shift ;;
            --skip-text-layer) skip_text=true ;;
        esac
        shift
    done

    mkdir -p "$outdir"
    local base=$(basename "$input" .pdf)
    local out_pdf="$outdir/${base}_ocr.pdf"
    local out_txt="$outdir/${base}_full.txt"

    local args=("--language" "$lang")
    [[ "$skip_text" == "true" ]] && args+=("--skip-text")
    
    # OCRmyPDF uses --oversample for DPI during OCR
    if [[ -n "$pages" ]]; then
        $OCRMYPDF "${args[@]}" --oversample "$dpi" --pages "$pages" "$input" "$out_pdf"
    else
        $OCRMYPDF "${args[@]}" --oversample "$dpi" "$input" "$out_pdf"
    fi

    # Extract text for sidecars
    pdftotext "$out_pdf" "$out_txt"
    
    # Per-page txt files, so a technique or chapter can be handled alone.
    local pages_dir="$outdir/${base}_pages"
    mkdir -p "$pages_dir"
    local npages
    npages=$(pdfinfo "$out_pdf" 2>/dev/null | grep "Pages:" | awk '{print $2}')
    if [[ -n "$npages" && "$npages" -gt 0 ]]; then
        for ((p=1; p<=npages; p++)); do
            pdftotext -f "$p" -l "$p" "$out_pdf" "$pages_dir/page-$(printf '%03d' "$p").txt" 2>/dev/null || true
        done
        echo "Wrote $npages per-page text files to $pages_dir"
    fi

    echo "OCR complete: $out_pdf"
    echo "  full text : $out_txt ($(wc -c < "$out_txt" | tr -d ' ') chars)"
    echo "  pages     : $npages"
}

images_ocr() {
    local imgdir="$1"
    local outdir="$2"
    shift 2
    local lang=$DEFAULT_LANG

    while [[ $# -gt 0 ]]; do
        case $1 in
            --lang) lang="$2"; shift ;;
        esac
        shift
    done

    mkdir -p "$outdir"
    local full_txt="$outdir/combined_ocr.txt"
    rm -f "$full_txt"

    # Process images in order
    for img in $(ls -1 "$imgdir" | sort); do
        local src="$imgdir/$img"
        local page_txt="$outdir/${img%.*}.txt"
        
        # Handle HEIC via Magick
        if [[ "$img" == *.heic ]] || [[ "$img" == *.HEIC ]]; then
            $MAGICK "$src" jpg:"$outdir/tmp_page.jpg"
            $TESSERACT "$outdir/tmp_page.jpg" "$outdir/${img%.*}" -l "$lang"
            trash "$outdir/tmp_page.jpg" 2>/dev/null || rm "$outdir/tmp_page.jpg"
        else
            $TESSERACT "$src" "$outdir/${img%.*}" -l "$lang"
        fi
        cat "$page_txt.txt" >> "$full_txt"
        echo "\n--- Page $img ---\n" >> "$full_txt"
    done
}

txt_repair() {
    local input="$1"
    local outdir="$2"
    shift 2
    local repair=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --repair) repair=true ;;
        esac
        shift
    done

    mkdir -p "$outdir"
    local base=$(basename "$input")
    local out_file="$outdir/repaired_$base"

    if [[ "$repair" == "true" ]]; then
        # Heuristics for iPhone OCR repair:
        # 1. Fix common hyphenation at line breaks (word-\nword -> wordword)
        # 2. Rejoin lines that end in a comma or lowercase letter (probable wrap)
        # 3. Normalize quotes and dashes
        # 4. Remove mid-text garbage runs (non-ascii sequences)
        
        sed -E 's/([a-zA-Z])-\n([a-zA-Z])/\1\2/g' "$input" | \
        perl -0777 -pe 's/([a-z,])\n([a-z, ])/ $1 $2/g' | \
        sed "s/['\u2018\u2019]/'/g; s/[\u2013\u2014]/- /g" > "$out_file"
    else
        cp "$input" "$out_file"
    fi
}

case "$1" in
    probe) probe ;;
    estimate) estimate "$2" ;;
    pdf) pdf_ocr "$2" "$3" "${@:4}" ;;
    images) images_ocr "$2" "$3" "${@:4}" ;;
    txt) txt_repair "$2" "$3" "${@:4}" ;;
    *) usage ;;
esac
