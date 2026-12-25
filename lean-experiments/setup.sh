#!/bin/bash
set -eu
cd "$(dirname "$0")"
source_dir=${1:-"$HOME/melanieli_pf/optimizing-lean-agents/mathlib4"}
test "$(cat "$source_dir/lean-toolchain")" = leanprover/lean4:v4.9.0
mkdir -p runtime
cd "$source_dir"
target="$OLDPWD/runtime"
cp lean-toolchain "$target/"
cp .lake/packages/REPL/.lake/build/bin/repl "$target/"
lake env printenv LEAN_PATH | tr ':' '\n' | while read -r path; do
    case "$path" in
        /*) continue ;;
    esac
    test -d "$path" || continue
    mkdir -p "$target/$path"
    rsync -a --include='*/' --include='*.olean' --exclude='*' "$path/" "$target/$path/"
done
