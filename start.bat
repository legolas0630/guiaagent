@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "ARGS=serve"
if /i "%~1"=="lite" set "ARGS=serve --lite"

if not exist "web\index.html" (
  echo web\index.html was not found next to this launcher.
  echo Keep the full GuiaAgent folder, or install the wheel with:  pip install guiaagent
  pause
  exit /b 1
)

where uv >nul 2>nul
if errorlevel 1 (
  where guiaagent >nul 2>nul
  if errorlevel 1 (
    echo GuiaAgent needs uv or an installed guiaagent command.
    echo Install uv from https://docs.astral.sh/uv/ and run this again,
    echo or install the wheel with:  pip install guiaagent
    pause
    exit /b 1
  )
  echo Starting installed guiaagent %ARGS% ...
  guiaagent %ARGS%
) else (
  echo Starting GuiaAgent from source %ARGS% ...
  uv run guiaagent %ARGS%
)

echo.
echo GuiaAgent stopped.
pause >nul