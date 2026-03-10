#!/bin/bash
# ─────────────────────────────────────────────
#  Start both services locally for development
#  Run from project root: bash start-dev.sh
# ─────────────────────────────────────────────

echo ""
echo "🚀 Starting LocalServe Hybrid Stack"
echo "   Node.js Gateway  → :3000 (public, Meta webhook)"
echo "   Python Bot Engine→ :8000 (internal only)"
echo ""

# Start Python bot engine in background
echo "🐍 Starting Python bot engine..."
cd bot-engine
pip install -r requirements.txt -q
python main.py &
PYTHON_PID=$!
cd ..

# Wait for Python to be ready
sleep 3
echo "✅ Python engine running (PID $PYTHON_PID)"

# Start Node.js gateway
echo "🟢 Starting Node.js gateway..."
cd webhook-gateway
npm install --silent
npm run dev &
NODE_PID=$!
cd ..

echo ""
echo "════════════════════════════════════"
echo "Both services running!"
echo "  Webhook URL : http://localhost:3000/webhook"
echo "  Bot Engine  : http://localhost:8000"
echo ""
echo "Next: run 'npx ngrok http 3000' in another terminal"
echo "Then register the ngrok URL as your Meta webhook"
echo "════════════════════════════════════"
echo ""
echo "Press Ctrl+C to stop both"

# Wait and cleanup on exit
trap "kill $PYTHON_PID $NODE_PID 2>/dev/null; echo 'Stopped.'" EXIT
wait
