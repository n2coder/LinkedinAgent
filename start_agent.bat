@echo off
setlocal enabledelayedexpansion
echo ============================================
echo   LinkedIn Outreach Agent
echo ============================================
echo.

cd /d "%~dp0local_agent"

:: ── First-run: create .env from template ─────────────────────────────────────
if not exist ".env" (
    if not exist ".env.example" (
        echo ERROR: .env.example not found. Make sure you have the full agent folder.
        pause & exit /b 1
    )
    copy ".env.example" ".env" >nul
    echo  *** FIRST-TIME SETUP ***
    echo.
    echo  A configuration file was created at:
    echo    %cd%\.env
    echo.
    echo  Open it in Notepad and set these two values:
    echo.
    echo    BACKEND_URL   = https://your-app.onrender.com
    echo    AGENT_API_KEY = the key shown in your Render dashboard
    echo.
    echo  Then save and run this file again.
    echo.
    start notepad ".env"
    pause & exit /b 0
)

:: ── Show which backend this agent connects to ─────────────────────────────────
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if /i "%%A"=="BACKEND_URL" set BACKEND=%%B
)
if defined BACKEND (
    echo [agent] Backend: !BACKEND!
) else (
    echo [agent] WARNING: BACKEND_URL not set in .env
)
echo.

:: ── Locate or download uv (no Python install required) ───────────────────────
set UV=
where uv >nul 2>&1 && set UV=uv

if not defined UV (
    if exist "uv.exe"                               set UV="%cd%\uv.exe"
    if exist "%USERPROFILE%\.local\bin\uv.exe"      set UV="%USERPROFILE%\.local\bin\uv.exe"
    if exist "%APPDATA%\uv\bin\uv.exe"              set UV="%APPDATA%\uv\bin\uv.exe"
)

if not defined UV (
    echo [setup] Downloading uv (one-time, ~10 MB)...
    powershell -NoProfile -Command ^
        "try { $p = '%cd%'; $z = Join-Path $p 'uv_tmp.zip';" ^
        "Invoke-WebRequest -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' -OutFile $z -UseBasicParsing;" ^
        "Expand-Archive -Path $z -DestinationPath $p -Force;" ^
        "Remove-Item $z -Force;" ^
        "Write-Host 'uv ready.' } catch { Write-Host $_.Exception.Message; exit 1 }"
    if errorlevel 1 (
        echo.
        echo ERROR: Could not download uv. Check your internet connection.
        echo If you are behind a proxy, install Python 3.10+ from https://python.org
        echo and re-run this script.
        pause & exit /b 1
    )
    set UV="%cd%\uv.exe"
)

:: ── Create virtual environment (auto-downloads Python 3.12 if needed) ─────────
if not exist ".venv\Scripts\python.exe" (
    echo [setup] Setting up Python 3.12 (downloads automatically if not installed)...
    %UV% venv .venv --python 3.12
    if errorlevel 1 (
        echo ERROR: Could not create environment. See message above.
        pause & exit /b 1
    )
)

:: ── Install / update Python packages ─────────────────────────────────────────
echo [setup] Checking packages...
%UV% pip install -r requirements.txt --python .venv\Scripts\python.exe --quiet
if errorlevel 1 (
    echo ERROR: Package install failed. See message above.
    pause & exit /b 1
)

:: ── Install Playwright browser (Chromium, ~150 MB, cached after first run) ────
echo [setup] Checking browser...
.venv\Scripts\python.exe -m playwright install chromium --with-deps
if errorlevel 1 (
    echo ERROR: Browser install failed. See message above.
    pause & exit /b 1
)

echo.
echo ============================================
echo   Agent starting  —  press Ctrl+C to stop
echo ============================================
echo.

.venv\Scripts\python.exe -m executor.main %*

echo.
echo [agent] Stopped.
pause
