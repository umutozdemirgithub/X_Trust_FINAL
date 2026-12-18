@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe scripts\check_architecture.py || exit /b 1
.venv\Scripts\python.exe -m ruff check src scripts tests || exit /b 1
.venv\Scripts\python.exe -m black --workers 1 --check src scripts tests || exit /b 1
.venv\Scripts\python.exe -m mypy src/xtrust || exit /b 1
