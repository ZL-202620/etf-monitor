@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ETF Monitor v2.3

echo ============================================================
echo   ETF Monitor v2.3 - Launcher
echo   [1] Start Local Server (Bypass Proxy, Default 3s)
echo   [2] Start Local Server (System Network)
echo   [3] Preview Static Site (http://127.0.0.1:8001)
echo   [4] Export Static Data and Push to GitHub
echo   [5] Sync Latest Data and Push to GitHub
echo ============================================================
choice /c 12345 /n /t 3 /d 1 /m "Enter 1-5 (auto 1 in 3s): "

if errorlevel 5 goto PUSH_GH_SYNC
if errorlevel 4 goto PUSH_GH_FAST
if errorlevel 3 goto PREVIEW_STATIC
if errorlevel 2 goto RUN_NORMAL
if errorlevel 1 goto RUN_DIRECT

:RUN_DIRECT
set ETF_BYPASS_PROXY=1
goto START_SERVER

:RUN_NORMAL
set ETF_BYPASS_PROXY=0
goto START_SERVER

:START_SERVER
call :ENSURE_ENV
if errorlevel 1 (
    pause
    exit /b 1
)
echo.
echo [RUN] Starting local server at http://127.0.0.1:8000 ...
".venv\Scripts\python.exe" server.py
pause
exit /b 0

:PREVIEW_STATIC
call :ENSURE_ENV
if errorlevel 1 (
    pause
    exit /b 1
)
if not exist "docs\data\recent.json" (
    echo [PREP] Exporting static data first...
    set ETF_BYPASS_PROXY=1
    ".venv\Scripts\python.exe" export_static.py
)
echo.
echo [RUN] Starting static preview at http://127.0.0.1:8001
start "" "http://127.0.0.1:8001"
".venv\Scripts\python.exe" -m http.server 8001 --directory docs --bind 127.0.0.1
pause
exit /b 0

:PUSH_GH_FAST
call :ENSURE_ENV
if errorlevel 1 (
    pause
    exit /b 1
)
set ETF_BYPASS_PROXY=1
echo.
echo [1/2] Exporting static data to docs\data\ ...
".venv\Scripts\python.exe" export_static.py --fetch-nav
if errorlevel 1 (
    echo [ERROR] Export failed.
    pause
    exit /b 1
)
goto GIT_COMMIT_PUSH

:PUSH_GH_SYNC
call :ENSURE_ENV
if errorlevel 1 (
    pause
    exit /b 1
)
set ETF_BYPASS_PROXY=1
echo.
echo [1/2] Syncing latest klines and shares, then exporting...
".venv\Scripts\python.exe" export_static.py --sync-local
if errorlevel 1 (
    echo [ERROR] Sync/export failed.
    pause
    exit /b 1
)
goto GIT_COMMIT_PUSH

:GIT_COMMIT_PUSH
where git >nul 2>nul
if errorlevel 1 (
    echo [DONE] Static files exported to docs\data\. Git not found.
    pause
    exit /b 0
)
if not exist ".git" (
    echo [DONE] Static files exported to docs\data\. Not a git repo yet.
    pause
    exit /b 0
)
echo.
echo [2/2] Committing and pushing to GitHub (main)...
git add docs/ .github/ export_static.py etf_catalog.py data_engine.py server.py index.html config.json requirements.txt .gitignore
git diff --cached --quiet
if not errorlevel 1 (
    echo [DONE] No changes to push.
    pause
    exit /b 0
)
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH:mm"') do set "TS=%%i"
git commit -m "chore: update ETF static data (%TS%)"
git push origin main
pause
exit /b 0

:ENSURE_ENV
set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if "%PY_CMD%"=="" (
    where py >nul 2>nul && set "PY_CMD=py -3"
)
if "%PY_CMD%"=="" (
    echo [ERROR] Python not found. Please install Python 3.9+ and check Add Python to PATH.
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
    echo [ENV] Creating virtual environment .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        exit /b 1
    )
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, akshare, apscheduler, pandas" >nul 2>nul
if errorlevel 1 (
    echo [ENV] Installing dependencies via Tsinghua mirror...
    ".venv\Scripts\python.exe" -m pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    )
    ".venv\Scripts\python.exe" -m pip uninstall -y py-mini-racer >nul 2>nul
)
exit /b 0
