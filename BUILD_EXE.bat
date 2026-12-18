@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --console --onefile --name XTrustGate src\xtrust\infrastructure\gate_entry.py
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onedir --name XTrust --paths src src\xtrust\ui\main.py
if errorlevel 1 exit /b 1
copy /y dist\XTrustGate.exe dist\XTrust\XTrustGate.exe >nul
exit /b %errorlevel%
