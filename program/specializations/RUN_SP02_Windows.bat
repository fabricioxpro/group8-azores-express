@echo off
rem SP02 propulsion matching, Baseline A: double-click this file.
cd /d "%~dp0"
for %%v in (3.13 3.12 3.14 3.11 3.10) do (
    py -%%v -c "pass" >nul 2>&1 && (
        py -%%v run_sp02.py
        goto :eof
    )
)
python --version >nul 2>&1 && (
    python run_sp02.py
    goto :eof
)
echo Python 3.10 to 3.14 was not found.
echo Install it from https://www.python.org/downloads/  (tick "Add python.exe to PATH") and double-click this file again.
pause
