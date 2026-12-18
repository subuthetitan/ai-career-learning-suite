@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "FOUND=0"
for %%S in (backend frontend) do (
  if exist ".run\%%S.pid" (
    set /p PID=<".run\%%S.pid"
    setlocal EnableDelayedExpansion
    if not "!PID!"=="" (
      taskkill /PID !PID! /T /F >nul 2>nul
      echo Stopped %%S ^(PID !PID!^)
    )
    endlocal
    del ".run\%%S.pid" >nul 2>nul
    set "FOUND=1"
  )
)
if "%FOUND%"=="0" echo Nothing to stop: no recorded SYNAPSE processes.
if /i not "%~1"=="nopause" if /i not "%~1"=="nowait" timeout /t 2 >nul
exit /b 0
