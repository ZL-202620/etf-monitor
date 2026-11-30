@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 预览纯静态实时版 v2.0 (GitHub Pages 效果)

echo ============================================================
echo   本地预览纯静态实时版 v2.0 (docs/index.html)
echo ============================================================

set "PY_EXE=.venv\Scripts\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

if not exist "docs\data\recent.json" (
    echo [1/2] 检测到尚未导出静态数据，正在从本地 etf_monitor.db 导出...
    set ETF_BYPASS_PROXY=1
    "%PY_EXE%" export_static.py
)

echo [2/2] 正在启动本地静态预览服务: http://127.0.0.1:8001
echo       (不会与本地动态版 8000 端口冲突，关闭本窗口即可停止预览)
start "" "http://127.0.0.1:8001"
"%PY_EXE%" -m http.server 8001 --directory docs --bind 127.0.0.1
pause
