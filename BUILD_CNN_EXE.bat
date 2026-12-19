@echo off
setlocal
cd /d "%~dp0"
.venv\Scripts\python.exe -c "import torch" || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onedir --name XTrustCNN --paths src --collect-all numpy --collect-all scipy --collect-all sklearn --collect-all imblearn --collect-all sklearn_compat --copy-metadata imbalanced-learn --collect-all torch --hidden-import numpy._core._exceptions --add-data "src/xtrust/ui/Studio.qml;." --add-data "src/xtrust/ui/icons;icons" src\xtrust\ui\quick.py || exit /b 1
