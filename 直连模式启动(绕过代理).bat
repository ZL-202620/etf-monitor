@echo off
chcp 65001 >nul
cd /d "%~dp0"
set ETF_BYPASS_PROXY=1
title A股全维度 ETF 实时监测台 v2.0 (本地动态版-直连绕过代理)

echo ============================================================
echo   A股全维度 ETF 实时监测台 v2.0 (本地动态版-直连绕过代理)
echo ============================================================

set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if "%PY_CMD%"=="" (
    where py >nul 2>nul && set "PY_CMD=py -3"
)
if "%PY_CMD%"=="" (
    echo [错误] 未检测到 Python，请先安装 Python 3.9+ 并勾选 Add Python to PATH。
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] 首次运行：正在创建独立虚拟环境 .venv ...
    %PY_CMD% -m venv .venv
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, akshare, apscheduler, pandas" >nul 2>nul
if errorlevel 1 (
    echo [2/3] 正在安装所需依赖（清华镜像加速）...
    ".venv\Scripts\python.exe" -m pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    )
)

echo [3/3] 正在启动本地动态版服务 (http://127.0.0.1:8000) ...
".venv\Scripts\python.exe" server.py
pause
