@echo off
setlocal
cd /d "%~dp0"
py -3.11 -c "import sys,struct; assert sys.platform=='win32' and struct.calcsize('P')==8" || exit /b 1
if exist requirements-win311.lock exit /b 1
if exist wheelhouse exit /b 1
mkdir wheelhouse || exit /b 1
py -3.11 -m pip --isolated download --index-url https://pypi.org/simple --only-binary=:all: --dest wheelhouse -r requirements-resolve.txt || exit /b 1
py -3.11 scripts\wheel_lock.py wheelhouse requirements-win311.candidate.lock || exit /b 1
echo Candidate lock generated. Review provenance before promoting to requirements-win311.lock.
