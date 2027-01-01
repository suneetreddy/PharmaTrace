@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m streamlit run app\frontend\main.py --server.address 127.0.0.1
exit /b %errorlevel%
