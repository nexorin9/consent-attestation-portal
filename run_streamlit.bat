@echo off
REM 启动Streamlit Web应用
cd /d "%~dp0"
streamlit run app.py --server.port 8501