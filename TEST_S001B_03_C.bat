@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
.venv\Scripts\python.exe scripts\run_scientific_tests.py tests/test_data_hub.py tests/test_presentation.py tests/test_explorer.py tests/test_scientific.py tests/test_dashboard.py tests/test_charts.py tests/test_preprocessing.py tests/test_advanced_preprocessing.py tests/test_fitted_validation.py tests/test_model_training.py tests/test_lock.py tests/test_advanced_models.py tests/test_boosting.py || exit /b 1
.venv\Scripts\python.exe scripts\check_architecture.py || exit /b 1
.venv\Scripts\python.exe scripts\qml_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\science_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\chart_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\preprocessing_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\advanced_preprocessing_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\fitted_validation_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\model_training_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\advanced_model_smoke.py || exit /b 1
.venv\Scripts\python.exe scripts\boosting_smoke.py || exit /b 1
echo S001B-03-C AUTOMATED GATES PASSED
exit /b 0
