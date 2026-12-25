@echo off
rem Double-click to open PropCut in your web browser. Needs Python 3 (python.org). Your footage stays on this computer; the pages load fonts and an animation library from the internet.
rem The date comes from Python, not from %DATE%, because Windows writes %DATE% differently on every regional setting.
for /f %%i in ('python -c "import datetime;print(datetime.date.today().isoformat())"') do set "TODAY=%%i"
if not defined TODAY (echo Python 3 was not found. Install it from python.org, then try again.& pause & exit /b 1)
set "PROJ=%USERPROFILE%\PropCut-Video\%TODAY%"
python "%~dp0intake_server.py" --open --project "%PROJ%"
if errorlevel 1 pause
