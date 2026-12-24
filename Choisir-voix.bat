@echo off
cd /d "%~dp0"
python banques.py
if errorlevel 1 pause