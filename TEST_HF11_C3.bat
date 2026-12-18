@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
.venv\Scripts\python.exe -m pytest -q tests/test_data_hub.py tests/test_presentation.py tests/test_explorer.py tests/test_scientific.py tests/test_dashboard.py tests/test_charts.py || exit /b 1
.venv\Scripts\python.exe scripts\check_architecture.py || exit /b 1
.venv\Scripts\python.exe scripts\qml_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\science_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\chart_smoke.py || exit /b 1
echo HF11-C3 AUTOMATED GATES PASSED
exit /b 0
