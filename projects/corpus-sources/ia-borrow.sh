#!/usr/bin/env bash
# Fill in Internet Archive credentials, then borrow + fetch OCR text.
#
# The credentials file is read from disk (never passed on the command line),
# so nothing lands in shell history or in the process list.
#
#   1. Edit the creds file:
#        ${EDITOR:-vi} ~/.openclaw/secrets/ia-creds.json
#      (replace REPLACE_WITH_YOUR_IA_EMAIL / REPLACE_WITH_YOUR_IA_PASSWORD)
#
#   2. Verify login:
#        ./ia-borrow.sh --check
#
#   3. Borrow the books and pull their text:
#        ./ia-borrow.sh
#        ./ia-borrow.sh --only eslforactionprob00auer
#
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CREDS="${IA_CREDS:-$HOME/.openclaw/secrets/ia-creds.json}"
OUTDIR="${IA_OUTDIR:-$HERE/texts}"

# The two lending-only books from Brett's stack.
DEFAULT_IDS=(
  eslforactionprob00auer      # ESL for Action: Problem Posing at Work (1987)
  problemposingatw0000wall     # Problem-Posing at Work: A Popular Educator's Guide (2004)
)

if [[ ! -f "$CREDS" ]]; then
  echo "missing credentials file: $CREDS" >&2
  exit 1
fi

if grep -q "REPLACE_WITH_YOUR_IA" "$CREDS"; then
  echo "credentials file still has placeholders: $CREDS" >&2
  echo "edit it first:  \${EDITOR:-vi} $CREDS" >&2
  exit 1
fi

chmod 600 "$CREDS" || true

case "${1:---borrow}" in
  --check)
    exec /usr/bin/python3 "$HERE/ia-loan.py" --creds "$CREDS" --list
    ;;
  --borrow|"")
    shift || true
    exec /usr/bin/python3 "$HERE/ia-loan.py" --creds "$CREDS" \
      --outdir "$OUTDIR" --identifiers "${DEFAULT_IDS[@]}" "$@"
    ;;
  *)
    exec /usr/bin/python3 "$HERE/ia-loan.py" --creds "$CREDS" \
      --outdir "$OUTDIR" "$@"
    ;;
esac
