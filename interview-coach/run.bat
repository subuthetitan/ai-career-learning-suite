@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "ROOT=%~dp0"
title FORGE Interview Coach launcher
set "NOBROWSER=0" & set "NOWAIT=0" & set "SETUP=0" & set "NOPAUSE=0"
:args
if "%~1"=="" goto argsdone
if /i "%~1"=="nobrowser" set "NOBROWSER=1"
if /i "%~1"=="nowait" set "NOWAIT=1"
if /i "%~1"=="setup" set "SETUP=1"
if /i "%~1"=="nopause" set "NOPAUSE=1"
shift
goto args
:argsdone
echo ==== FORGE Interview Coach ^(UI :3101, API :8101^) ====

rem ---- Prerequisite checks -------------------------------------------------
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
  echo         Install a newer Python from https://www.python.org/downloads/ and run this file again.
  goto fail
)
where node >nul 2>nul || ( echo [ERROR] Node.js was not found. Install Node.js 20 or newer ^(LTS^) from https://nodejs.org/ and run this file again. & goto fail )
where npm >nul 2>nul || ( echo [ERROR] npm was not found. Reinstall Node.js from https://nodejs.org/ & goto fail )
for /f %%V in ('node -p "process.versions.node.split('.')[0]"') do set "NODEMAJOR=%%V"
if %NODEMAJOR% LSS 20 ( echo [ERROR] Node.js 20 or newer is required ^(found major version %NODEMAJOR%^). Install it from https://nodejs.org/ & goto fail )
if not exist ".run" mkdir ".run"

rem ---- Python venv + deps (reinstall only when requirements change) ----
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  %PYEXE% -m venv ".venv" || goto fail
)
for /f %%H in ('powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA1 -LiteralPath '%ROOT%backend\requirements.txt').Hash"') do set "REQHASH=%%H"
set "OLDHASH="
if exist ".run\req.stamp" set /p OLDHASH=<".run\req.stamp"
if not "%REQHASH%"=="%OLDHASH%" (
  echo Installing Python dependencies ^(needs internet, a few minutes^)...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r "backend\requirements.txt" || goto fail
  >".run\req.stamp" echo %REQHASH%
)

rem ---- Frontend deps + build ----
if not exist "frontend\node_modules" (
  echo Installing frontend dependencies ^(first run, a few minutes^)...
  pushd "frontend"
  call npm ci --no-audit --no-fund
  popd
  if not exist "frontend\node_modules" ( echo [ERROR] npm install failed. Check your internet connection. & goto fail )
)
if not exist "frontend\dist\index.html" (
  echo Building frontend...
  pushd "frontend"
  call npm run build
  popd
  if not exist "frontend\dist\index.html" ( echo [ERROR] Frontend build failed. & goto fail )
)
if "%SETUP%"=="1" ( echo Setup complete. Nothing was started. & goto done )

rem ---- Start backend ----
call :alive backend
if "%ALIVE%"=="1" ( echo Backend already running from this project. ) else (
  call :portbusy 8101
  if "%BUSY%"=="1" ( echo [ERROR] Port 8101 is already used by another program. Close it ^(or run stop.bat if it is an old FORGE instance^) and retry. & goto fail )
  powershell -NoProfile -Command "$p=Start-Process -FilePath '%ROOT%.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8101' -WorkingDirectory '%ROOT%backend' -WindowStyle Hidden -PassThru; Set-Content -LiteralPath '%ROOT%.run\backend.pid' -Value $p.Id"
)
call :alive frontend
if "%ALIVE%"=="1" ( echo Frontend already running from this project. ) else (
  call :portbusy 3101
  if "%BUSY%"=="1" ( echo [ERROR] Port 3101 is already used by another program. Close it and retry. & goto fail )
  powershell -NoProfile -Command "$p=Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','npm run preview' -WorkingDirectory '%ROOT%frontend' -WindowStyle Hidden -PassThru; Set-Content -LiteralPath '%ROOT%.run\frontend.pid' -Value $p.Id"
)
if "%NOWAIT%"=="1" goto done
echo Waiting for services ^(the first start can take up to two minutes^)...
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 120;$i++){ try{ $a=(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8101/api/health -TimeoutSec 2).StatusCode; $b=(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:3101/ -TimeoutSec 2).StatusCode; if($a -eq 200 -and $b -eq 200){$ok=$true;break} }catch{}; Start-Sleep -Seconds 1 }; if($ok){exit 0}else{exit 1}"
if errorlevel 1 (
  echo [ERROR] Services did not become healthy within 120 s. Another program may be using port 8101 or 3101.
  goto fail
)
echo.
echo   UI : http://127.0.0.1:3101   ^(http://127.0.0.1:8101 also serves the built UI^)
echo   API: http://127.0.0.1:8101/api/health
echo   Stop with stop.bat
if "%NOBROWSER%"=="0" start "" "http://127.0.0.1:3101"
:done
if "%NOPAUSE%"=="0" if "%NOBROWSER%"=="0" if "%SETUP%"=="0" if "%NOWAIT%"=="0" pause
exit /b 0

:alive
set "ALIVE=0"
if not exist ".run\%1.pid" exit /b 0
set "PID="
set /p PID=<".run\%1.pid"
if not defined PID exit /b 0
powershell -NoProfile -Command "if(Get-Process -Id %PID% -ErrorAction SilentlyContinue){exit 0}else{exit 1}"
if not errorlevel 1 set "ALIVE=1"
exit /b 0

:portbusy
set "BUSY=0"
powershell -NoProfile -Command "if(Get-NetTCPConnection -State Listen -LocalPort %1 -ErrorAction SilentlyContinue){exit 1}else{exit 0}"
if errorlevel 1 set "BUSY=1"
exit /b 0

:fail
echo.
echo Startup failed. See messages above.
if /i not "%NOPAUSE%"=="1" pause
exit /b 1
