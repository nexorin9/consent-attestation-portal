@echo off
REM 启动FastAPI后端服务
cd /d "%~dp0"
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload