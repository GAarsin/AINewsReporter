@echo off

cd /d "%~dp0"

echo 窗口需保持打开；关闭窗口即停止定时任务。

echo.

call run.bat --daemon

pause


