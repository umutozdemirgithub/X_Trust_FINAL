@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m xtrust.infrastructure.update %*
exit /b %errorlevel%
