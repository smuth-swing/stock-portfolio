@echo off
chcp 65001 >nul
pushd "%~dp0"
set PYTHON_EXE=C:\Users\zerod\AppData\Local\Programs\Python\Python312\python.exe
set PYTHONW_EXE=C:\Users\zerod\AppData\Local\Programs\Python\Python312\pythonw.exe
set SERVER_SCRIPT=server.py

REM 5000번 포트 리스닝 여부 확인 (이미 실행 중이면 종료)
netstat -ano | findstr :5000 | findstr LISTENING >nul
if %errorlevel% equ 0 exit /b

REM 기존 auto_github_uploader 중복 실행 방지를 위해 종료 (숨김 실행)
wscript //nologo "%~dp0kill_uploader_hidden.vbs" >nul 2>&1

REM 백그라운드에서 auto_github_uploader 실행 (pythonw로 숨김 실행)
start /B "" "%PYTHONW_EXE%" auto_github_uploader.py

REM Flask 서버 실행 (로그를 server_log.txt에 기록)
"%PYTHON_EXE%" "%SERVER_SCRIPT%" >> server_log.txt 2>&1
popd
