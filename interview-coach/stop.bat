@echo off
setlocal
cd /d "%~dp0"
for %%S in (backend frontend) do (
  if exist ".run\%%S.pid" (
    set /p PID=<".run\%%S.pid"
    call :kill %%S
  )
)
echo Stopped FORGE Interview Coach services started by run.bat.
if /i not "%~1"=="nopause" if /i not "%~1"=="nowait" pause
exit /b 0
:kill
set /p PID=<".run\%1.pid"
taskkill /PID %PID% /T /F >nul 2>nul
del ".run\%1.pid" >nul 2>nul
exit /b 0
