@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto fail
)
set "PY=.venv\Scripts\python.exe"
if not exist ".venv\installed.txt" goto install
fc /b requirements.txt .venv\installed.txt >nul
if not errorlevel 1 goto start
:install
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto fail
copy /y requirements.txt .venv\installed.txt >nul
:start
"%PY%" -m streamlit run app.py --server.address localhost
if errorlevel 1 goto fail
exit /b 0
:fail
echo Please check Python 3.12, your connection and README.md.
pause
exit /b 1
