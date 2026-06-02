@echo off
cd /d "%~dp0"
if "%~1"=="" (
  echo.
  echo News Reporter — 请在后面加参数：
  echo   run.bat --once    立即发一封并退出
  echo   run.bat --daemon  常驻，按 .env 里 DAILY_HOUR 每天发送
  echo.
  echo 也可双击：run-once.bat  或  run-daemon.bat
  echo.
  exit /b 2
)
title AINewsReporter
if exist .venv\Scripts\NewsReporter.exe (
  .venv\Scripts\NewsReporter.exe main.py %*
) else if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe main.py %*
) else (
  python main.py %*
)
