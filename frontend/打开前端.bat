@echo off
chcp 65001 >nul
title AppStation 前端入口
setlocal

echo ============================================
echo   AppStation 本地界面入口
echo ============================================
echo.
echo   [1] 启动真实 React 前端
echo   [2] 退出
echo.
choice /c 12 /n /m "请选择 (1/2)"
if errorlevel 2 exit /b 0
if errorlevel 1 start "" "%~dp0启动真实前端.bat"

endlocal
