@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m scripts.init_db
exit /b %errorlevel%
