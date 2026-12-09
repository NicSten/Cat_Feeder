#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
build_dir="$(mktemp -d)"
trap 'rm -rf -- "$build_dir"' EXIT
for source in "$project_dir"/tests/host/*_test.cpp; do
  test_name="$(basename -- "$source" .cpp)"
  "${CXX:-g++}" -std=c++11 -Wall -Wextra -Werror \
    -I"$project_dir/tests/host/stubs" -I"$project_dir/include" \
    "$source" "$project_dir/src/fdxb.cpp" "$project_dir/src/rotor.cpp" -o "$build_dir/$test_name"
  "$build_dir/$test_name"
done
