@echo off
setlocal
cd /d "%~dp0\..\.."
set "TOPIC2_CONFIG=%CD%\deploy\topic2_test\config.test.yaml"
set "TOPIC2_DB_PATH=%CD%\deploy\topic2_test\topic2_test.db"
set "TOPIC2_AUTO_SEED_FIXTURE=true"
set "TOPIC2_PYTHON=python"
if exist "%CD%\.venv\Scripts\python.exe" set "TOPIC2_PYTHON=%CD%\.venv\Scripts\python.exe"
"%TOPIC2_PYTHON%" -m uvicorn apps.topic2_backend.main:app --host 127.0.0.1 --port 8010
