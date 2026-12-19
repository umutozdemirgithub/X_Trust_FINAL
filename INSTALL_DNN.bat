@echo off
setlocal
cd /d "%~dp0"
if not exist requirements-dnn-win311.lock exit /b 1
py -3.11 scripts\check_lock.py requirements-dnn-win311.lock || exit /b 1
findstr /b /c:"torch==2.10.0 " requirements-dnn-win311.lock >nul || exit /b 1
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv || exit /b 1
if not defined XTRUST_WHEELHOUSE set "XTRUST_WHEELHOUSE=%~dp0dnn-wheelhouse"
set "PIP_CONFIG_FILE=NUL"
.venv\Scripts\python.exe -m pip --disable-pip-version-check install --no-cache-dir --no-index --find-links "%XTRUST_WHEELHOUSE%" --require-hashes --only-binary=:all: -r requirements-dnn-win311.lock || exit /b 1
.venv\Scripts\python.exe -m pip check || exit /b 1
.venv\Scripts\python.exe -c "import torch; assert torch.__version__.split('+')[0]=='2.10.0'; print(torch.__version__)" || exit /b 1
