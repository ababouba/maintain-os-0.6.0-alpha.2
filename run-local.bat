@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\runtime"
python -m maintain_os --db "%CD%\data\maintain-os.sqlite3"
endlocal
