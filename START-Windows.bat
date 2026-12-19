@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto check
py -3 -m venv .venv || goto error
:check
.venv\Scripts\python.exe -c "import flask, sklearn, numpy" 2>nul && goto start
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
:start
.venv\Scripts\python.exe run.py %* || goto error
exit /b
:error
echo Check your Python installation and internet connection. See README.md.
pause
