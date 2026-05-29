#!/bin/bash
# Slack Archive Viewer - Mac Launcher
# Double-click this file to start

cd "$(dirname "$0")"

echo "======================================"
echo "  Slack Archive Viewer"
echo "  Author: Mark Yang | v1.2.0"
echo "======================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[!] Error: Python 3 not found"
    echo "    Please install Python: https://www.python.org/downloads/"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

# Check/Install Flask
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "[*] Installing Flask..."
    pip3 install flask --user -q
fi

echo "[*] Starting server..."
echo ""

python3 slack_viewer.py
