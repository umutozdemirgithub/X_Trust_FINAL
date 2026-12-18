@echo off
setlocal
cd /d "%~dp0"
py -3.11 -c "import sys,struct; assert sys.platform=='win32' and struct.calcsize('P')==8" || exit /b 1
if exist dnn-wheelhouse exit /b 1
if exist requirements-dnn-win311.candidate.lock exit /b 1
mkdir dnn-wheelhouse || exit /b 1
py -3.11 -m pip --isolated download --index-url https://pypi.org/simple --only-binary=:all: --dest dnn-wheelhouse -r requirements-win311.lock --require-hashes || exit /b 1
py -3.11 -m pip --isolated download --index-url https://pypi.org/simple --only-binary=:all: --dest dnn-wheelhouse -c requirements-dnn-constraints.txt torch==2.10.0 || exit /b 1
py -3.11 scripts\wheel_lock.py dnn-wheelhouse requirements-dnn-win311.candidate.lock || exit /b 1
 echo Review wheel provenance and candidate lock before promotion.
