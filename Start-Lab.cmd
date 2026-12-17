@echo off
cd /d "%~dp0"
if not exist ".lab-env\Scripts\python.exe" python -m venv .lab-env
if errorlevel 1 goto fail
.lab-env\Scripts\python.exe -c "import flask, sklearn, reportlab" 2>nul
if errorlevel 1 .lab-env\Scripts\python.exe -m pip install "Flask>=3.1,<4" scikit-learn==1.8.0 "reportlab>=4.4,<5"
if errorlevel 1 goto fail
.lab-env\Scripts\python.exe dashboard.py --desktop
if not errorlevel 1 exit /b
:fail
echo Check Python 3.11 or 3.12, internet access for setup and port 8765.
pause
