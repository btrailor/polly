#!/bin/bash
# Capture a reproducible build of an Aleph Blackfin module inside the
# aleph-builder container, and emit a machine-readable build report.
#
# This is the module twin of capture_build.sh. It keeps the three
# properties that make a build report comparable:
#
#   1. FIXED BUILD PATH. The build always happens at /tmp/aleph inside
#      the container. Object files embed source paths, so building at
#      two different paths would make every object differ for reasons
#      unrelated to the change under test.
#
#   2. CLEAN FIRST. Stale .o and .d files are deleted before the build.
#      The host tree carries residue from earlier builds -- and from an
#      older source layout entirely -- and make would then skip
#      recompiling, so the artefact would describe a mixture of trees.
#
#   3. RELATIVE LAYOUT PRESERVED. A module Makefile refers to ../../dsp
#      and ../../bfin_lib, and includes ../../bfin_lib/bfin_lib.mk. The
#      build therefore has to run inside the copied tree at the same
#      depth, not against the mounted source.
#
# The report uses the same schema as the BEES build report
# (aleph.build-report.v1) so one gate can validate either, with the
# artefact list and the expected toolchain supplied per module.
#
# Usage:
#   build_module.sh --source-dir DIR --out-dir DIR --module NAME
#                   [--label NAME]
#
# Environment:
#   ALEPH_DOCKER    docker binary (auto-detected if unset)
#   ALEPH_PLATFORM  docker platform (default: linux/amd64)
#   ALEPH_IMAGE     toolchain image (default: aleph-builder)
set -euo pipefail

SOURCE_DIR=""
OUT_DIR=""
MODULE=""
LABEL="module"

while [ $# -gt 0 ]; do
  case "$1" in
    --source-dir) SOURCE_DIR="$2"; shift 2 ;;
    --out-dir)    OUT_DIR="$2";    shift 2 ;;
    --module)     MODULE="$2";     shift 2 ;;
    --label)      LABEL="$2";      shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$SOURCE_DIR" ] || [ -z "$OUT_DIR" ] || [ -z "$MODULE" ]; then
  echo "usage: $0 --source-dir DIR --out-dir DIR --module NAME [--label NAME]" >&2
  exit 2
fi

PLATFORM="${ALEPH_PLATFORM:-linux/amd64}"
IMAGE="${ALEPH_IMAGE:-aleph-builder}"

find_docker() {
  if [ -n "${ALEPH_DOCKER:-}" ] && [ -x "$ALEPH_DOCKER" ]; then
    echo "$ALEPH_DOCKER"; return 0
  fi
  if command -v docker >/dev/null 2>&1; then
    command -v docker; return 0
  fi
  for c in /Applications/Docker.app/Contents/Resources/bin/docker \
           "$HOME/.docker/bin/docker" \
           /usr/local/bin/docker /opt/homebrew/bin/docker; do
    [ -x "$c" ] && { echo "$c"; return 0; }
  done
  return 1
}

if ! DOCKER="$(find_docker)"; then
  echo "FAIL: docker not found (set ALEPH_DOCKER to its path)" >&2
  exit 3
fi

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"
SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd)"

if [ ! -d "$SOURCE_DIR/modules/$MODULE" ]; then
  echo "FAIL: no module directory at $SOURCE_DIR/modules/$MODULE" >&2
  exit 2
fi

if ! "$DOCKER" info >/dev/null 2>&1; then
  echo "FAIL: docker daemon is not reachable" >&2
  exit 3
fi

# Record what was built, from the host, where git is available.
GIT_HEAD=""
GIT_DIRTY=""
if git -C "$SOURCE_DIR" rev-parse HEAD >/dev/null 2>&1; then
  GIT_HEAD="$(git -C "$SOURCE_DIR" rev-parse HEAD)"
  if [ -n "$(git -C "$SOURCE_DIR" status --porcelain 2>/dev/null)" ]; then
    GIT_DIRTY="true"
  else
    GIT_DIRTY="false"
  fi
fi

cat > /tmp/aleph-module-inner.sh <<INNER
#!/bin/bash
set -uo pipefail

SRC=/host
WORK=/tmp/aleph
OUT=/out
MODULE=$MODULE

export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:\$PATH

rm -rf "\$WORK"
mkdir -p "\$WORK"
( cd "\$SRC" && tar -cf - --exclude=.git . ) | ( cd "\$WORK" && tar -xf - )

# Remove every stale object and dependency file.
find "\$WORK" \\( -name '*.o' -o -name '*.d' \\) -delete

cd "\$WORK/modules/\$MODULE"

BUILD_LOG="\$OUT/build.log"
: > "\$BUILD_LOG"

{
  echo "== toolchain =="
  bfin-elf-gcc --version 2>&1 | head -1
  echo "== module =="
  echo "module=\$MODULE"
  echo "== build =="
} >> "\$BUILD_LOG"

make >> "\$BUILD_LOG" 2>&1
MAKE_STATUS=\$?

echo "make_exit=\$MAKE_STATUS" >> "\$BUILD_LOG"

# Always collect whatever artefacts exist, even on failure.
mkdir -p "\$OUT/artifacts"
find . -maxdepth 1 -type f \( -name '*.ldr' -o -name '*.dsc' -o -name '*.elf' \\) \
    -exec cp {} "\$OUT/artifacts/" \; 2>/dev/null || true

mkdir -p "\$OUT/tree"
( cd "\$WORK" && find . \\( -name '*.d' -o -name '*.o' \\) -print0 \
    | while IFS= read -r -d '' f; do
        mkdir -p "\$OUT/tree/\$(dirname "\$f")"
        cp "\$f" "\$OUT/tree/\$f"
      done )

exit \$MAKE_STATUS
INNER

set +e
"$DOCKER" run --rm --platform="$PLATFORM" \
  -v "$SOURCE_DIR:/host:ro" \
  -v "$OUT_DIR:/out" \
  -v /tmp/aleph-module-inner.sh:/inner.sh:ro \
  "$IMAGE" bash /inner.sh
DOCKER_STATUS=$?
set -e

{
  echo "{"
  echo "  \"schema\": \"aleph.build-report.v1\","
  echo "  \"label\": \"$LABEL\","
  echo "  \"kind\": \"module\","
  echo "  \"module\": \"$MODULE\","
  echo "  \"source_dir\": \"$SOURCE_DIR\","
  echo "  \"git_head\": \"$GIT_HEAD\","
  echo "  \"git_dirty\": \"$GIT_DIRTY\","
  echo "  \"docker_exit\": $DOCKER_STATUS,"
  echo "  \"image\": \"$IMAGE\","
  echo "  \"platform\": \"$PLATFORM\","
  echo "  \"captured_at\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\""
  echo "}"
} > "$OUT_DIR/meta.json"

if [ "$DOCKER_STATUS" -ne 0 ]; then
  echo "FAIL: container build failed (docker exit $DOCKER_STATUS)" >&2
  [ -f "$OUT_DIR/build.log" ] && tail -40 "$OUT_DIR/build.log" >&2
  exit 4
fi

echo "PASS: container module build completed ($MODULE)"
exit 0
