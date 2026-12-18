@echo off
setlocal EnableExtensions
cd /d "%~dp0"
rem Stops ONLY the processes recorded by this project's launchers (.run\*.pid in each app folder).
call "%~dp0interview-coach\stop.bat" nopause
call "%~dp0learning-assistant\stop.bat" nopause
echo.
echo Done. Ports 3101/8101 and 3102/8102 are released if the apps were started from this folder.
if /i not "%~1"=="nopause" pause
exit /b 0
