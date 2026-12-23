@echo off
cd /d "%~dp0"
set VENV=%USERPROFILE%\.faceless-shorts\studio-venv
python -m pip install --user -q uv
python -m uv python install 3.11
if not exist "%VENV%" python -m uv venv --python 3.11 "%VENV%"
python -m uv pip install --python "%VENV%\Scripts\python.exe" -q bpy numpy pillow
"%VENV%\Scripts\python.exe" -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"
python studio\assets.py
echo.
echo 3D studio ready. Add  style=3d  to a job, or set "style": "3d" in bot\config.json
pause
