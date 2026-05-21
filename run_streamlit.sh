#!/bin/bash
# 启动Streamlit Web应用
cd "$(dirname "$0")"
streamlit run app.py --server.port 8501