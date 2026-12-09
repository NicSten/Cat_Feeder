#!/usr/bin/env bash
# Host regression tests: no PlatformIO, no hardware. Needs Bash and a C++11 compiler.
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
build_dir="$(mktemp -d)"
trap 'rm -rf -- "$build_dir"' EXIT
cxx() { "${CXX:-g++}" -std=c++11 -Wall -Wextra -Werror -I"$project_dir/tests/host/stubs" -I"$project_dir/include" "$@"; }
for source in "$project_dir"/tests/host/*_test.cpp; do
  test_name="$(basename -- "$source" .cpp)"
  [ "$test_name" = phases_test ] && continue
  cxx "$source" "$project_dir/src/fdxb.cpp" "$project_dir/src/rotor.cpp" -o "$build_dir/$test_name"
  "$build_dir/$test_name"
done
# Feature flags for every deployment phase, with and without Wi-Fi.
for phase in 1 2 3; do
  for wifi in "" -DFEEDER_NO_WIFI; do
    cxx -DFEEDER_PHASE="$phase" $wifi "$project_dir/tests/host/phases_test.cpp" -o "$build_dir/phases_test"
    "$build_dir/phases_test"
  done
done
# Phase 4 must refuse to build until its firmware exists.
if echo '#include "phases.h"' | cxx -DFEEDER_PHASE=4 -x c++ -fsyntax-only - 2>/dev/null; then
  echo "phase 4 unexpectedly builds" >&2; exit 1
fi
echo "Phase 4: correctly refused (not written yet)"
