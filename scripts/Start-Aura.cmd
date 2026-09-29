@echo off
setlocal
cd /d "%~dp0.."
echo Starting Synapse with AuraDB at http://127.0.0.1:8011/
".venv\Scripts\python.exe" -u "scripts\run_aura.py"
if errorlevel 1 pause
