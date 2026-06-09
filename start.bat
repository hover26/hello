@echo off
chcp 65001 >nul
title 🍅 番茄钟

echo.
echo 🍅 正在启动桌面番茄钟...
echo.

:: 切换到脚本所在目录（解决中文路径问题）
cd /d "%~dp0"

:: 尝试 pythonw（无窗口后台运行）或 python（普通运行）
where pythonw >nul 2>&1
if %errorlevel% EQU 0 (
    start "" pythonw "pomodoro.py"
    echo ✅ 番茄钟已启动！
    goto :end
)

where python >nul 2>&1
if %errorlevel% EQU 0 (
    echo ℹ️ 使用 python.exe 启动...
    start "" python "pomodoro.py"
    echo ✅ 番茄钟已启动！
    goto :end
)

echo ❌ 找不到 Python！请确认已安装 Python 3.x
echo 下载地址: https://www.python.org/downloads/
pause
exit /b 1

:end
echo.
echo 💡 如果窗口没出现，可以手动运行:
echo    python "%~dp0pomodoro.py"
timeout /t 2 /nobreak >nul
