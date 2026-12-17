#!/usr/bin/env bash
# Prints per-chapter word counts (headings excluded) and the total.
cd "$(dirname "$0")/chapters" || exit 1
total=0
for f in *.md; do
  n=$(grep -v '^#' "$f" | wc -w)
  total=$((total+n))
  printf '%6d  %s\n' "$n" "$f"
done
printf '%6d  TOTAL\n' "$total"
