#!/usr/bin/env bash
# macOS / Linux 一键运行
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "[错误] 未检测到 python3，请先安装 Python 3.8+。"
    exit 1
fi

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "[提示] 未检测到 tkinter。"
    echo "  Ubuntu/Debian : sudo apt install python3-tk"
    echo "  Fedora        : sudo dnf install python3-tkinter"
    echo "  macOS(Homebrew): brew install python-tk"
    exit 1
fi

echo "正在启动 赛博模拟吸烟 ..."
exec python3 main.py
