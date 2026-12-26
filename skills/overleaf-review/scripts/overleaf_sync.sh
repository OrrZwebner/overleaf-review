#!/usr/bin/env bash
# Sync a local git clone of an Overleaf project, and optionally compile it.
#
#   overleaf_sync.sh [--clone DIR] [--main FILE] [--outdir DIR] [--compile]
#                    [--keep-local | --push MESSAGE]
#
#   (default)        pull; stop with exit 3 and show the diff if tracked files have local edits
#   --keep-local     stash the local edits, pull, restore them (they stay uncommitted)
#   --push MESSAGE   commit the modified tracked files (by name, never `git add -A`) with
#                    MESSAGE, pull --rebase, push (3 tries, never force)
#   --compile        run latexmk on a copy, so no build files land in the clone
#   --clone DIR      the clone (default: the current directory)
#   --main FILE      the main .tex file (default: main.tex)
#   --outdir DIR     where the PDF and build files go (default: a new temporary directory)
#
# Exit codes: 0 ok, 2 bad arguments, 3 local edits (nothing changed), 4 stash restore
# conflict (stash kept), 5 pull or push failed, 6 compile failed.
set -uo pipefail

CLONE="$PWD"; MAIN="main.tex"; OUTDIR=""; COMPILE=0; MODE="safe"; PUSH_MSG=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --clone) CLONE="${2:-}"; shift 2 ;;
    --main) MAIN="${2:-}"; shift 2 ;;
    --outdir) OUTDIR="${2:-}"; shift 2 ;;
    --compile) COMPILE=1; shift ;;
    --keep-local) MODE="keep"; shift ;;
    --push) MODE="push"; PUSH_MSG="${2:-}"; shift; [[ $# -gt 0 ]] && shift ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[[ "$MODE" == "push" && -z "$PUSH_MSG" ]] && { echo "--push needs a commit message" >&2; exit 2; }
[[ -n "$OUTDIR" && "$OUTDIR" != /* ]] && OUTDIR="$PWD/$OUTDIR"
cd "$CLONE" 2>/dev/null || { echo "no clone at $CLONE" >&2; exit 2; }
git rev-parse --git-dir >/dev/null 2>&1 || { echo "$CLONE is not a git repository" >&2; exit 2; }

BEFORE="$(git rev-parse --short HEAD)"
DIRTY="$(git status --porcelain --untracked-files=no)"
pull() { git pull --rebase -q 2>&1 || { git rebase --abort 2>/dev/null; echo "PULL FAILED"; return 1; }; }

case "$MODE" in
  safe)
    if [[ -n "$DIRTY" ]]; then
      echo "LOCAL EDITS (not committed; nothing pulled):"; git diff; exit 3
    fi
    pull || exit 5 ;;
  keep)
    if [[ -n "$DIRTY" ]]; then
      git stash push -q -m "overleaf_sync" || exit 5
      if ! pull; then git stash pop -q; exit 5; fi
      git stash pop -q || { echo "CONFLICT: the local edits are kept in 'git stash list'"; exit 4; }
      echo "Local edits kept, not committed:"; git diff --stat
    else
      pull || exit 5
    fi ;;
  push)
    if [[ -n "$DIRTY" ]]; then
      FILES=(); while IFS= read -r f; do FILES+=("$f"); done < <(git diff HEAD --name-only)
      git add -- "${FILES[@]}" && git commit -q -m "$PUSH_MSG" || exit 5
      echo "Committed: ${FILES[*]}"
    fi
    pull || exit 5
    ok=0
    for _ in 1 2 3; do
      if git push -q origin HEAD; then ok=1; break; fi
      pull || exit 5
    done
    [[ $ok == 1 ]] || { echo "PUSH FAILED after 3 tries"; exit 5; }
    echo "Pushed." ;;
esac
echo "HEAD: $BEFORE -> $(git rev-parse --short HEAD)"

[[ $COMPILE == 0 ]] && exit 0
command -v latexmk >/dev/null || { echo "latexmk is not installed; compile in Overleaf instead"; exit 6; }
[[ -z "$OUTDIR" ]] && OUTDIR="$(mktemp -d)"
mkdir -p "$OUTDIR/src"
git archive HEAD | tar -x -C "$OUTDIR/src" || exit 6
(cd "$OUTDIR/src" && latexmk -pdf -interaction=nonstopmode "$MAIN") >"$OUTDIR/latexmk.out" 2>&1
RC=$?
LOG="$OUTDIR/src/${MAIN%.tex}.log"; PDF="$OUTDIR/src/${MAIN%.tex}.pdf"
echo "COMPILE: latexmk exit $RC, $(grep -c '^! ' "$LOG" 2>/dev/null || true) errors"
grep -E 'Citation .* undefined|Reference .* undefined' "$LOG" 2>/dev/null | sort -u | head -20
[[ -f "$PDF" ]] && echo "PDF: $PDF"
[[ $RC == 0 && -f "$PDF" ]] || exit 6
