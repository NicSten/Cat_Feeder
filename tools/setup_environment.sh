#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
for tool in uv node npm; do
  command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 1; }
done
node -e 'if (Number(process.versions.node.split(".")[0]) < 24) throw new Error("Node.js 24+ required")'
export UV_CACHE_DIR="${UV_CACHE_DIR:-$repo_dir/.cache/uv}"
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$repo_dir/.cache}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-$repo_dir/.cache/matplotlib}"
venv_dir="${CAT_FEEDER_ENV_DIR:-$repo_dir/.venv}"
if [ ! -x "$venv_dir/bin/python" ]; then uv venv "$venv_dir" --python 3.12; fi
uv pip sync --python "$venv_dir/bin/python" "$repo_dir/tools/environment-requirements.lock.txt"
cd "$repo_dir/software"
npm ci --cache "$repo_dir/.cache/npm" --no-audit --no-fund
"$venv_dir/bin/python" -c 'import cadquery, trimesh, platformio; print("Python development tools available")'
echo "Setup complete. Activate $venv_dir/bin/activate; read docs/DEVELOPMENT_HANDOFF.md for tests and startup."
