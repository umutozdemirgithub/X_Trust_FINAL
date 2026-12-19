@echo off
setlocal
cd /d "%~dp0"
call TEST_E01.bat || exit /b 1
set "PYTHONPATH=%~dp0src"
.venv\Scripts\python.exe tests\test_workflow_state.py || exit /b 1
.venv\Scripts\python.exe tests\test_workflow_roles.py || exit /b 1
.venv\Scripts\python.exe tests\test_report_provenance.py || exit /b 1
.venv\Scripts\python.exe scripts\combo_interaction_smoke.py || exit /b 1
.venv\Scripts\python.exe tests\test_hf05_preflight.py || exit /b 1
.venv\Scripts\python.exe scripts\cnn_workflow_smoke.py || exit /b 1
echo HF05 AUTOMATED GATES PASSED
exit /b 0
