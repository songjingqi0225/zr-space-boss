#!/bin/bash
cd "$(dirname "$0")"

echo "Starting backend..."
cd backend
python -m uvicorn app:app --reload --port 8000 &
BACKEND_PID=$!

echo "Starting frontend..."
cd ../frontend
python -m http.server 5500 &
FRONTEND_PID=$!

echo ""
echo "Backend:  http://127.0.0.1:8000  (PID: $BACKEND_PID)"
echo "Frontend: http://127.0.0.1:5500  (PID: $FRONTEND_PID)"
echo "Press Ctrl+C to stop both."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
