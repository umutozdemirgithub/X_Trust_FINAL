@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\smoke_exe.py
exit /b %errorlevel%
