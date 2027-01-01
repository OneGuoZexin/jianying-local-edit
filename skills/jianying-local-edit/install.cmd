@echo off
setlocal
where py.exe >nul 2>&1
if errorlevel 1 goto fallback
py.exe -3.11 -S -B -X utf8 "%~dp0install.py" %*
exit /b %errorlevel%
:fallback
where python.exe >nul 2>&1
if errorlevel 1 (
    echo Install Windows x64 Python 3.11 first.
    exit /b 1
)
python.exe -S -B -X utf8 "%~dp0install.py" %*
exit /b %errorlevel%
