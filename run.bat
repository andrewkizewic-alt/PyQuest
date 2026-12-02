@echo off
rem Double-click to start PyQuest.
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw -m pyquest) || (python -m pyquest)
