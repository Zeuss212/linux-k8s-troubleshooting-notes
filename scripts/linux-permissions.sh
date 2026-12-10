#!/bin/sh
set -eu

lab_dir=$(mktemp -d)
trap 'chmod 700 "$lab_dir" 2>/dev/null || true; chmod 600 "$lab_dir/sample.txt" 2>/dev/null || true; rm -rf "$lab_dir"' EXIT HUP INT TERM
printf 'synthetic record\n' > "$lab_dir/sample.txt"
chmod 000 "$lab_dir/sample.txt"
if cat "$lab_dir/sample.txt" >/dev/null 2>&1; then
  echo 'Expected a permission error for the current non-root user' >&2
  exit 1
fi
printf 'Before: current user cannot read mode 000 file\n'
chmod 600 "$lab_dir/sample.txt"
test "$(cat "$lab_dir/sample.txt")" = 'synthetic record'
printf 'After: owner can read mode 600 file\n'
