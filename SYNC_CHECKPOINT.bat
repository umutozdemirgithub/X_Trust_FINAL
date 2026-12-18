@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=src
.venv\Scripts\python.exe scripts\reconcile_checkpoint.py %*
exit /b %errorlevel%
