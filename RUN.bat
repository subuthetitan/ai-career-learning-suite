@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AI Career and Learning Suite
rem Usage: RUN.bat [interview|learning|both] [nobrowser] [nopause]
set "CHOICE=" & set "NOPAUSE=0" & set "NOBROWSER=" & set "PASS="
:args
if "%~1"=="" goto argsdone
if /i "%~1"=="interview" set "CHOICE=1"
if /i "%~1"=="learning" set "CHOICE=2"
if /i "%~1"=="both" set "CHOICE=3"
if /i "%~1"=="nopause" set "NOPAUSE=1"
if /i "%~1"=="nobrowser" set "NOBROWSER=nobrowser"
shift
goto args
:argsdone
if defined CHOICE goto launch

:menu
cls
echo ============================================================
echo   AI Career and Learning Suite
echo ============================================================
echo.
echo   1  FORGE Interview Coach        http://localhost:3101
echo   2  SYNAPSE Learning Assistant   http://localhost:3102
echo   3  Start both
echo   4  Stop everything
echo   0  Exit
echo.
echo  (If you have not run SETUP.bat yet, the first launch will do the
echo   setup automatically; SYNAPSE then downloads about 1 GB.)
echo.
choice /c 12340 /n /m "Choose an option: "
set "CHOICE=%errorlevel%"
if "%CHOICE%"=="5" exit /b 0
if "%CHOICE%"=="4" ( call "%~dp0STOP.bat" nopause & pause & goto menu )

:launch
set "PASS=nopause %NOBROWSER%"
if "%CHOICE%"=="1" call "%~dp0interview-coach\run.bat" %PASS%
if "%CHOICE%"=="2" call "%~dp0learning-assistant\run.bat" %PASS%
if "%CHOICE%"=="3" (
  call "%~dp0interview-coach\run.bat" %PASS%
  call "%~dp0learning-assistant\run.bat" %PASS%
)
echo.
if "%CHOICE%"=="1" echo Interview Coach:    http://localhost:3101
if "%CHOICE%"=="2" echo Learning Assistant: http://localhost:3102
if "%CHOICE%"=="3" ( echo Interview Coach:    http://localhost:3101 & echo Learning Assistant: http://localhost:3102 )
echo Run STOP.bat when you are finished.
if "%NOPAUSE%"=="0" pause
exit /b 0
