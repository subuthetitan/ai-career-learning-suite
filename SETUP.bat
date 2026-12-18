@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AI Career and Learning Suite - setup
rem Usage: SETUP.bat [interview|learning|all] [nopause] [yes]
set "WHAT=all" & set "NOPAUSE=0" & set "ASSUME=0"
:args
if "%~1"=="" goto argsdone
if /i "%~1"=="interview" set "WHAT=interview"
if /i "%~1"=="learning" set "WHAT=learning"
if /i "%~1"=="all" set "WHAT=all"
if /i "%~1"=="nopause" set "NOPAUSE=1" & set "ASSUME=1"
if /i "%~1"=="yes" set "ASSUME=1"
shift
goto args
:argsdone

echo ============================================================
echo   AI Career and Learning Suite - one-time setup
echo   FORGE Interview Coach + SYNAPSE Learning Assistant
echo ============================================================
echo.
echo  Needs: Python 3.10+ and Node.js 20+ on PATH, plus internet access.
echo  What it does: creates a private .venv per app, installs Python and
echo  npm packages, and builds each web UI. No API key is needed.
echo.
echo  FORGE Interview Coach : about 300 MB download, a few minutes.
echo  SYNAPSE Learning Asst.: about 1 GB of Python packages (PyTorch,
echo     ChromaDB, sentence-transformers), about 3 GB free disk, and a 90 MB
echo     embedding model downloaded on first use. Allow 10-20 minutes.
echo.
if "%ASSUME%"=="0" (
  choice /m "Continue with setup of: %WHAT%"
  if errorlevel 2 ( echo Cancelled. & goto end )
)

if /i not "%WHAT%"=="learning" (
  echo.
  echo ---- [1/2] FORGE Interview Coach ----
  call "%~dp0interview-coach\run.bat" setup nopause
  if errorlevel 1 ( echo [FAILED] Interview Coach setup failed. See the messages above. & goto end )
)
if /i not "%WHAT%"=="interview" (
  echo.
  echo ---- [2/2] SYNAPSE Learning Assistant ----
  call "%~dp0learning-assistant\run.bat" setup nopause
  if errorlevel 1 ( echo [FAILED] Learning Assistant setup failed. See the messages above. & goto end )
)
echo.
echo Setup complete. Next: double-click RUN.bat
:end
if "%NOPAUSE%"=="0" pause
exit /b 0
