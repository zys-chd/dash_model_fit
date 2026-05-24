"""开发启动脚本 — 自动分配可用端口"""
import os
import sys
import socket
import webbrowser
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from layouts.main import layout
from callbacks import register_all

register_all()
app.layout = layout


def _free_port():
    """获取一个系统自动分配的空闲端口"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


if __name__ == "__main__":
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"启动 Dash 分布拟合工具...")
    print(f"浏览器访问: {url}")

    # 延迟打开浏览器
    def _open():
        import time
        time.sleep(1)
        webbrowser.open(url)
    threading.Thread(target=_open, daemon=True).start()

    app.run(debug=False, host="127.0.0.1", port=port)
