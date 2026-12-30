@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Missing Python environment. Follow README installation instructions.
 if not defined MULE_NO_BROWSER pause
 exit /b 1
)
".venv\Scripts\python.exe" -m backend.launcher start
if errorlevel 1 (
 if not defined MULE_NO_BROWSER pause
 exit /b 1
)
