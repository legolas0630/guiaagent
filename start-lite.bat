@echo off
setlocal EnableExtensions
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
  where guiaagent-lite >nul 2>nul
  if errorlevel 1 (
    echo GuiaAgent Lite needs uv or an installed guiaagent-lite command.
    echo Install uv from https://docs.astral.sh/uv/ and run this again,
    echo or install the wheel with:  pip install guiaagent
    pause
    exit /b 1
  )
  echo Starting GuiaAgent Lite from the installed package ...
  guiaagent-lite
) else (
  echo Starting GuiaAgent Lite from source ...
  uv run guiaagent-lite
)

echo.
echo GuiaAgent Lite stopped.
pause >nul