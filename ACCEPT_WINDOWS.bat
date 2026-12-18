@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" exit /b 2
py -3.11 scripts\acceptance.py "%~1"
exit /b %errorlevel%
