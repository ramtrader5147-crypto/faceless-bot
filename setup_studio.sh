#!/bin/bash
# One-time setup for the 3D studio: Blender (bpy module) in its own Python 3.11 env + GitHub assets (robot + props)
set -e
cd "$(dirname "$0")"
VENV="$HOME/.faceless-shorts/studio-venv"
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null 2>&1 || python3 -m pip install --user -q uv || pip install --user -q uv
uv python install 3.11
[ -d "$VENV" ] || uv venv --python 3.11 "$VENV"
PY="$VENV/bin/python"
uv pip install --python "$PY" -q bpy numpy pillow
"$PY" -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"
python3 studio/assets.py | grep -E "robot|SKIPPED" || true
echo "3D studio ready. Use it with:  style=3d  (per job)  or  \"style\": \"3d\"  in bot/config.json"
