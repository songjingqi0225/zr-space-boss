#!/bin/bash
# ════════════════════════════════════════
# 峥嵘空间智能决策系统 — 内网部署脚本
# 用法: bash deploy.sh
# ════════════════════════════════════════

echo ""
echo "  ╔══════════════════════════════════════╗"
echo "  ║  峥嵘空间智能决策系统 — 部署          ║"
echo "  ╚══════════════════════════════════════╝"
echo ""

# Check Python
python3 --version > /dev/null 2>&1 || python --version > /dev/null 2>&1 || {
    echo "[ERROR] Python not found. Install Python 3.10+"
    exit 1
}
PYTHON=$(command -v python3 || command -v python)

# Install dependencies
echo "[1/4] Installing dependencies..."
cd "$(dirname "$0")/backend"
$PYTHON -m pip install -r requirements.txt -q

# Check .env
if [ ! -f .env ]; then
    echo "[ERROR] backend/.env not found! Copy .env.example and fill in API keys."
    exit 1
fi

# Get local IP for mobile access
LOCAL_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || ipconfig 2>/dev/null | grep -oP 'IPv4.*: \K[\d.]+' | head -1)

# Start backend
echo "[2/4] Starting backend (port 8000)..."
cd "$(dirname "$0")/backend"
nohup $PYTHON -m uvicorn app:app --host 0.0.0.0 --port 8000 > /dev/null 2>&1 &
echo "  Backend PID: $!"

# Start frontend
echo "[3/4] Starting frontend (port 5500)..."
cd "$(dirname "$0")/frontend"
nohup $PYTHON -m http.server 5500 --bind 0.0.0.0 > /dev/null 2>&1 &
echo "  Frontend PID: $!"

sleep 3

echo "[4/4] Ready!"
echo ""
echo "  ╔══════════════════════════════════════╗"
echo "  ║  PC端:                               ║"
echo "  ║    http://localhost:5500             ║"
echo "  ║                                      ║"
echo "  ║  手机端 (同一WiFi):                   ║"
echo "  ║    http://${LOCAL_IP}:5500/mobile/   ║"
echo "  ║                                      ║"
echo "  ║  API:                                ║"
echo "  ║    http://${LOCAL_IP}:8000           ║"
echo "  ╚══════════════════════════════════════╝"
echo ""
echo "  Ctrl+C to stop."
wait
