#!/bin/bash
# 启动FastAPI后端服务
cd "$(dirname "$0")"
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload