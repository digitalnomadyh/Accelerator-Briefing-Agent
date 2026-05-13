@echo off
REM Accelerator Briefing Agent — Quick Launch
REM Double-click this file to start the app

echo.
echo  Accelerator Briefing Agent
echo  ===========================
echo  Starting app...
echo  Opens in your browser at http://localhost:8501
echo.

cd /d "%~dp0"
python -m streamlit run main.py

pause
