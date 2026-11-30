@echo off
cd /d "%~dp0"
python paris_graphie_archicad.py
if errorlevel 1 pause
