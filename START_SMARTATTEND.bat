@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
  py -3 -m venv .venv
  call .venv\Scripts\activate.bat
  python -m pip install -r requirements.txt
  if not exist config.py copy config.example.py config.py >nul
  python seed_demo.py
  start "SmartAttend AI" http://127.0.0.1:5000
  python run.py
  goto :end
)

set "BUNDLED_PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%BUNDLED_PY%" (
  if not exist config.py copy config.example.py config.py >nul
  "%BUNDLED_PY%" seed_demo.py
  start "SmartAttend AI" http://127.0.0.1:5000
  "%BUNDLED_PY%" run.py
  goto :end
)

echo Python was not found. Install Python 3.10+ from https://www.python.org/downloads/windows/
pause
:end
endlocal
