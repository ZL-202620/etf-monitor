@echo off
chcp 65001 >nul
cd /d "%~dp0"
set ETF_BYPASS_PROXY=1
title 一键导出静态数据并推送至 GitHub Pages (v2.0)

echo ============================================================
echo   A股 ETF 监测台 v2.0 - 一键导出并推送 GitHub Pages
echo ============================================================
echo.
echo 请选择导出模式：
echo   [1] 直接导出本地现有 etf_monitor.db 数据（最快，约2秒）
echo   [2] 先在国内网络增量更新最新日K与官方份额，再导出（推荐每日/兜底用）
echo.
set /p MODE_CHOICE="请输入 1 或 2 后按回车（默认 1）: "
if "%MODE_CHOICE%"=="" set "MODE_CHOICE=1"

set "PY_EXE=.venv\Scripts\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

if "%MODE_CHOICE%"=="2" (
    echo.
    echo [1/3] 正在增量更新本地日K与官方份额并导出静态包...
    "%PY_EXE%" export_static.py --sync-local
) else (
    echo.
    echo [1/3] 正在从本地 etf_monitor.db 导出静态包到 docs/data/ ...
    "%PY_EXE%" export_static.py --fetch-nav
)

if errorlevel 1 (
    echo [错误] 静态数据导出失败，请检查 Python 环境。
    pause
    exit /b 1
)

where git >nul 2>nul
if errorlevel 1 (
    echo.
    echo [提示] 静态数据已成功导出至 docs\data\！
    echo 未检测到 Git，如需自动推送请先安装 Git，或手动把本文件夹上传到 GitHub。
    pause
    exit /b 0
)

if not exist ".git" (
    echo.
    echo [提示] 静态数据已成功导出至 docs\data\！
    echo 当前文件夹尚未关联 GitHub 仓库。请参考「使用与GitHub部署说明.txt」完成首次 git remote 绑定后，
    echo 以后每次双击本脚本即可自动提交并推送更新在线网页！
    pause
    exit /b 0
)

echo.
echo [2/3] 正在提交更新到 Git...
git add docs/ .github/ export_static.py etf_catalog.py data_engine.py server.py index.html config.json requirements.txt .gitignore
git diff --cached --quiet
if not errorlevel 1 (
    echo [完成] 数据无变化，无需推送。
    pause
    exit /b 0
)

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH:mm"') do set "TS=%%i"
git commit -m "chore: update ETF static data (%TS%)"

echo.
echo [3/3] 正在推送到 GitHub (main 分支)...
git push origin main
if errorlevel 1 (
    echo [提示] 推送失败，请检查网络连接（推送 GitHub 时需开启代理）或分支名称是否为 main。
) else (
    echo.
    echo ✅ 推送成功！等待约 30-60 秒后，你的 GitHub Pages 在线网页将自动更新！
)
pause
