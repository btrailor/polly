#!/bin/bash
# Build the Kenpo Student Handbook PDF

set -e

cd ~/.openclaw/workspace/projects/kenpo/kenpo-handbook

echo "=== Building Kenpo Student Handbook ==="
echo "Combining sections..."

# Combine all markdown files
cat handbook.md volume2.md volume3.md appendices.md > complete_handbook.md

echo "Building PDF with pandoc..."

# Build PDF with pandoc using LaTeX
pandoc complete_handbook.md \
  -o Student_Handbook.pdf \
  --pdf-engine=xelatex \
  -V geometry:margin=0.75in \
  -V papersize=letter \
  -V fontsize=10pt \
  -V linestretch=1.15 \
  --toc \
  --toc-depth=3 \
  -N \
  -H header.tex \
  --highlight-style=tango \
  2>&1 || {
    echo "xelatex failed, trying lualatex..."
    pandoc complete_handbook.md \
      -o Student_Handbook.pdf \
      --pdf-engine=lualatex \
      -V geometry:margin=0.75in \
      -V papersize=letter \
      -V fontsize=10pt \
      -V linestretch=1.15 \
      --toc \
      --toc-depth=3 \
      -N \
      -H header.tex \
      --highlight-style=tango
  }

echo "PDF built successfully!"
ls -la Student_Handbook.pdf
