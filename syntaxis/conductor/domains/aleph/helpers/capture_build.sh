#!/bin/bash
# Capture a reproducible build of the Aleph BEES firmware inside the
# aleph-builder container, and emit a machine-readable build report.
#
# This script is the ACTION half of the compile gate. The conductor runs
# gates with a hard-coded 15 second timeout (conductor.py:792) while
# actions take a configurable timeout (conductor.py:1162), so a Docker
# build -- minutes, not seconds -- cannot live in a gate. The build
# happens here; the gates validate the report this produces.
#
# Two properties make the report comparable, which is the whole point:
#
#   1. FIXED BUILD PATH. The build always happens at /tmp/aleph inside the
#      container. Object files embed source paths, so building the
#      baseline at /tmp/aleph and a candidate at /tmp/alephX would make
#      every object differ for reasons unrelated to the change under test.
#
#   2. CLEAN FIRST. The Aleph working tree accumulates stale .o and .d
#      files from earlier builds -- and from an older source layout
#      entirely (apps/src/app.d still points at avr32_lib/asf-3.7.3).
#      make would then skip recompiling those sources, and the object
#      universe would describe a mixture of two trees. Every .o and .d is
#      deleted before the build, so the report describes exactly the
#      sources handed in.
#
# Usage:
#   capture_build.sh --source-dir DIR --out-dir DIR [--label NAME]
#
# Environment:
#   ALEPH_DOCKER    docker binary (auto-detected if unset)
#   ALEPH_PLATFORM  docker platform (default: linux/amd64)
#   ALEPH_IMAGE     toolchain image (default: aleph-builder)

set -euo pipefail

SOURCE_DIR=""
OUT_DIR=""
LABEL="candidate"

while [ $# -gt 0 ]; do
  case "$1" in
    --source-dir) SOURCE_DIR="$2"; shift 2 ;;
    --out-dir)    OUT_DIR="$2";    shift 2 ;;
    --label)      LABEL="$2";      shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$SOURCE_DIR" ] || [ -z "$OUT_DIR" ]; then
  echo "usage: $0 --source-dir DIR --out-dir DIR [--label NAME]" >&2
  exit 2
fi

PLATFORM="${ALEPH_PLATFORM:-linux/amd64}"
IMAGE="${ALEPH_IMAGE:-aleph-builder}"

# Docker on macOS is not on PATH by default when installed as an app.
find_docker() {
  if [ -n "${ALEPH_DOCKER:-}" ] && [ -x "${ALEPH_DOCKER}" ]; then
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

cat > /tmp/aleph-capture-inner.sh <<'INNER'
#!/bin/bash
set -uo pipefail

SRC=/host
WORK=/tmp/aleph
OUT=/out

export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH

rm -rf "$WORK"
mkdir -p "$WORK"
# Copy the source tree without the git database: it is large and nothing
# in the build reads it.
( cd "$SRC" && tar -cf - --exclude=.git . ) | ( cd "$WORK" && tar -xf - )

# Remove every stale object and dependency file. The host tree carries
# residue from earlier builds and from an older source layout; make would
# treat those as up to date and silently skip recompiling.
find "$WORK" \( -name '*.o' -o -name '*.d' \) -delete

cd "$WORK/apps/bees"

BUILD_LOG="$OUT/build.log"
: > "$BUILD_LOG"

{
  echo "== toolchain =="
  avr32-gcc --version 2>&1 | head -1
  bfin-elf-gcc --version 2>&1 | head -1
  echo "== build =="
} >> "$BUILD_LOG"

make >> "$BUILD_LOG" 2>&1
MAKE_STATUS=$?

echo "make_exit=$MAKE_STATUS" >> "$BUILD_LOG"

# Always copy whatever artefacts exist, even on failure -- a failed build
# is exactly when the artefacts are worth looking at.
mkdir -p "$OUT/artifacts"
for f in aleph-bees.elf aleph-bees.hex aleph-bees.map; do
  [ -f "$f" ] && cp "$f" "$OUT/artifacts/" || true
done

# Dependency files define the object universe. Collect them together with
# the objects so the manifest can be derived without a second build.
mkdir -p "$OUT/tree"
( cd "$WORK" && find . \( -name '*.d' -o -name '*.o' \) -print0 \
    | while IFS= read -r -d '' f; do
        mkdir -p "$OUT/tree/$(dirname "$f")"
        cp "$f" "$OUT/tree/$f"
      done )

exit $MAKE_STATUS
INNER

set +e
"$DOCKER" run --rm --platform="$PLATFORM" \
  -v "$SOURCE_DIR:/host:ro" \
  -v "$OUT_DIR:/out" \
  -v /tmp/aleph-capture-inner.sh:/inner.sh:ro \
  "$IMAGE" bash /inner.sh
DOCKER_STATUS=$?
set -e

{
  echo "{"
  echo "  \"schema\": \"aleph.build-report.v1\","
  echo "  \"label\": \"$LABEL\","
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

echo "PASS: container build completed"
exit 0
