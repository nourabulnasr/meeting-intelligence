#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "Starting Meeting Intelligence System..."
echo ""

# Start FastAPI backend
uvicorn api.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!
echo "API running on http://localhost:8000  (PID $API_PID)"

sleep 2

# Start Streamlit frontend
streamlit run frontend/app.py --server.port 8501 --server.headless true &
UI_PID=$!
echo "UI  running on http://localhost:8501  (PID $UI_PID)"

echo ""
echo "Press Ctrl+C to stop both processes."

trap "kill $API_PID $UI_PID 2>/dev/null; echo 'Stopped.'" INT TERM
wait
