#!/bin/bash

if [ "$1" = "api" ]; then
    echo "Starting API server..."
    python deploy_server.py
elif [ "$1" = "streamlit" ]; then
    echo "Starting Streamlit UI..."
    streamlit run main.py --server.port=8501 --server.address=0.0.0.0
else
    echo "Usage: docker run <image> [api|streamlit]"
fi
