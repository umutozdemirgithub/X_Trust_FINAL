@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\diagnostics.py
exit /b %errorlevel%
