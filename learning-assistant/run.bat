@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title SYNAPSE Learning Assistant launcher

set "NOBROWSER=0"
set "NOWAIT=0"
set "SETUPONLY=0"
set "NOPAUSE=0"
:parse
if "%~1"=="" goto parsed
if /i "%~1"=="nobrowser" set "NOBROWSER=1"
if /i "%~1"=="nowait" set "NOWAIT=1"
if /i "%~1"=="setup" set "SETUPONLY=1"
if /i "%~1"=="nopause" set "NOPAUSE=1"
shift
goto parse
:parsed

set "PYEXE=python"
where python >nul 2>nul || set "PYEXE="
if not defined PYEXE ( where py >nul 2>nul && set "PYEXE=py -3" )
if not defined PYEXE (
  echo [ERROR] Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
  echo         and tick "Add python.exe to PATH" in the installer, then run this file again.
  goto fail
)
%PYEXE% -c "import sys; sys.exit(0 if sys.version_info[:2]>=(3,10) else 1)" >nul 2>nul || (
  echo [ERROR] Python 3.10 or newer is required. Installed version:
  %PYEXE% --version
  goto fail
)
where node >nul 2>nul || ( echo [ERROR] Node.js was not found. Install Node.js 20 or newer ^(LTS^) from https://nodejs.org/ and run this file again. & goto fail )
where npm >nul 2>nul || ( echo [ERROR] npm was not found. Reinstall Node.js from https://nodejs.org/ & goto fail )
for /f %%V in ('node -p "process.versions.node.split('.')[0]"') do set "NODEMAJOR=%%V"
if %NODEMAJOR% LSS 20 ( echo [ERROR] Node.js 20 or newer is required ^(found major version %NODEMAJOR%^). Install it from https://nodejs.org/ & goto fail )

if not exist ".run" mkdir ".run"

rem ---- Python virtual environment (re-installs only when requirements.txt changes)
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  %PYEXE% -m venv ".venv"
  if errorlevel 1 ( echo [ERROR] Could not create the virtual environment. & goto fail )
)
for /f "usebackq delims=" %%H in (`powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 -LiteralPath 'backend\requirements.txt').Hash"`) do set "REQHASH=%%H"
set "OLDHASH="
if exist ".venv\.req.sha" set /p OLDHASH=<".venv\.req.sha"
if not "%REQHASH%"=="%OLDHASH%" (
  echo.
  echo  NOTE: first-time setup downloads about 1 GB of Python packages ^(PyTorch etc.^), needs about 3 GB free disk
  echo  and an internet connection, and can take 10-20 minutes. The 90 MB embedding model is downloaded on first use.
  echo.
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>nul
  ".venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
  if errorlevel 1 ( echo [ERROR] pip install failed. Check your internet connection and re-run. & goto fail )
  >".venv\.req.sha" echo %REQHASH%
)

rem ---- Frontend dependencies and build
if not exist "frontend\node_modules" (
  echo Installing frontend dependencies...
  pushd "frontend"
  call npm ci --no-audit --no-fund
  if errorlevel 1 ( popd & echo [ERROR] npm install failed. & goto fail )
  popd
)
if not exist "frontend\dist\index.html" (
  echo Building the frontend...
  pushd "frontend"
  call npm run build
  if errorlevel 1 ( popd & echo [ERROR] Frontend build failed. & goto fail )
  popd
)
if not exist "sample_materials\CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf" (
  ".venv\Scripts\python.exe" "scripts\make_sample.py" >nul 2>nul
)

if "%SETUPONLY%"=="1" (
  echo Setup complete. Nothing was started.
  exit /b 0
)

set "PSARGS="
if "%NOBROWSER%"=="1" set "PSARGS=%PSARGS% -NoBrowser"
if "%NOWAIT%"=="1" set "PSARGS=%PSARGS% -NoWait"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\start.ps1"%PSARGS%
if errorlevel 1 goto fail

echo.
echo SYNAPSE is running.  UI: http://localhost:3102   (also http://localhost:8102)   API: http://localhost:8102/api/health
echo Stop it with stop.bat
if "%NOPAUSE%"=="0" if "%NOBROWSER%"=="0" if "%NOWAIT%"=="0" timeout /t 5 >nul
exit /b 0

:fail
echo.
echo Startup failed. See messages above and .run\*.log
if /i not "%NOPAUSE%"=="1" pause
exit /b 1
