@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-web\Scripts\python.exe" (
  py -3 -m venv .venv-web || python -m venv .venv-web || goto fail
)
".venv-web\Scripts\python.exe" -m pip install -r requirements.web.txt || goto fail
echo Keep this window open while grading. Press Ctrl+C to stop.
".venv-web\Scripts\python.exe" dashboard.py --open || goto fail
exit /b
:fail
echo Check Python, internet access and the messages above.
pause
exit /b 1
