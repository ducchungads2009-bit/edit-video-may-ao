@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==== CAP NHAT NHAMOI AI EDIT ====
echo Hay TAT app Nhamoi AI edit truoc khi cap nhat.
echo.
if not exist "%~dp0cap-nhat" goto chuagiainen
set "PY=%~dp0runtime\python\python.exe"
if not exist "%PY%" set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (where py >nul 2>nul && set "PY=py")
if not exist "%PY%" if not "%PY%"=="py" set "PY=python"
"%PY%" cap_nhat.py
pause
exit /b 0

:chuagiainen
echo [!] Khong thay thu muc cap-nhat\ - giai nen goi .zip VAO thu muc tool (noi co cai-dat.bat), chon ghi de, roi bam lai.
pause
exit /b 1
