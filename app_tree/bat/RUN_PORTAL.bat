@echo off
set "PORTAL=%~dp0..\..\app\main.py"
echo ----------------------------------------
echo Python : %ZYGOTE_PYTHONW%
echo Portal : %PORTAL%
echo ----------------------------------------
if "%ZYGOTE_PYTHONW%"=="" (echo ZYGOTE_PYTHONW is empty: run Setup in Zygote first. & pause & exit /b 1)
if not exist "%ZYGOTE_PYTHONW%" (echo That Python is not there: run Setup in Zygote again. & pause & exit /b 1)
start "" "%ZYGOTE_PYTHONW%" "%PORTAL%"
