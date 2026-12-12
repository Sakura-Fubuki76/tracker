@echo off
setlocal
cd /d "%~dp0"
python scripts\build.py
echo.
echo exit code: %errorlevel%
pause
