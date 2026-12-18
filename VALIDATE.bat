@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m compileall -q src || exit /b 1
.venv\Scripts\python.exe -m pytest -q
