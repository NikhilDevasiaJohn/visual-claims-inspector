PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

CONDA_PYTHON="/home/nikhil/miniconda3/envs/lang/bin/python"
UVICORN="/home/nikhil/miniconda3/envs/lang/bin/uvicorn"

echo "🚀 Starting Visual Claims Inspector..."
echo "   API  → http://127.0.0.1:8000"
echo "   UI   → http://localhost:8501"
echo "   Press Ctrl+C to stop both"
echo ""

# Free port 8000 if already in use
lsof -t -i:8000 | xargs -r kill -9 2>/dev/null
sleep 0.5

# Start uvicorn in background
$UVICORN app.main:app --reload &
API_PID=$!

# Wait for API to be ready
sleep 2

# Start Streamlit (foreground — Ctrl+C stops both)
$CONDA_PYTHON -m streamlit run streamlit_app.py

# When streamlit exits, kill the API too
kill $API_PID 2>/dev/null
echo "✅ Both services stopped."
