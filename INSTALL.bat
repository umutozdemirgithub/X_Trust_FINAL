@echo off
setlocal
cd /d "%~dp0"
py -3.11 scripts\check_lock.py requirements-win311.lock || exit /b 1
if not exist .venv\Scripts\python.exe (
 py -3.11 -m venv .venv || exit /b 1
)
.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements-win311.lock || exit /b 1
.venv\Scripts\python.exe -m pip check || exit /b 1
