@echo off
setlocal
cd /d "%~dp0"
.venv\Scripts\python.exe -c "import torch; assert torch.__version__.split('+')[0]=='2.10.0'" || exit /b 1
call TEST_S001B_03_D.bat || exit /b 1
exit /b 0
