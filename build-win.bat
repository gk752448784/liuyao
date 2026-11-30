@echo off
setlocal
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller
python -m unittest -v test_core.py
if errorlevel 1 exit /b 1
pyinstaller --noconfirm --clean --onedir --windowed --name liuyao liuyao_win.py
if errorlevel 1 exit /b 1
echo.
echo Build complete: dist\liuyao\liuyao.exe
endlocal
