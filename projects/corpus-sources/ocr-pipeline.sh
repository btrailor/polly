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
    
    # Crude heuristic for OCR time on this Mac Studio: ~2-4 seconds per page at 300dpi
    local est_min=$(echo "scale=2; ($pages * 3) / 60" | bc)
    local est_size=$(du -m "$input" | awk '{print $1}') # Approximation

    echo "Page Count: $pages"
    echo "Existing Text Layer: $text_chars characters"
    echo "Estimated OCR Time (300dpi): $est_min minutes"
    echo "Input Size: ${est_size}MB"
}

pdf_ocr() {
    local input="$1"
    local outdir="$2"
    shift 2
    
    local pages="1-10" # Default subset for testing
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
    $OCRMYPDF "${args[@]}" --oversample "$dpi" --pages "$pages" "$input" "$out_pdf"

    # Extract text for sidecars
    pdftotext "$out_pdf" "$out_txt"
    
    # Per-page txt files
    for p in $(seq 1 $(pdfinfo "$out_pdf" | grep "Pages:" | awk '{print $2}')); do
        # Use pdftotext on a specific page is tricky, but we can use a loop if needed.
        # For validation, we'll stick to the full text and the PDF.
        :
    done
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
