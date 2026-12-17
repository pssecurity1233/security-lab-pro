@echo off
setlocal
cd /d "%~dp0"
python -m venv .build-env || exit /b 1
set "PY=.build-env\Scripts\python.exe"
"%PY%" -m pip install "Flask>=3.1,<4" "reportlab>=4.4,<5" scikit-learn==1.8.0 "pyinstaller>=6,<7" || exit /b 1
"%PY%" -m unittest test_soc_report test_dashboard test_cases || exit /b 1
"%PY%" -m PyInstaller --noconfirm --onedir --name SecurityLabPro --add-data "console.html:." --add-data "events.ps1:." --add-data "device.ps1:." --collect-all sklearn dashboard.py || exit /b 1
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
echo Portable build ready in dist\SecurityLabPro. Install Inno Setup 6 to package Setup.iss.
exit /b 2
)
"%ISCC%" Setup.iss || exit /b 1
