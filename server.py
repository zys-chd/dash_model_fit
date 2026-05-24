"""生产服务器启动入口 — 使用 waitress，自动分配端口"""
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
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    host = "127.0.0.1"
    port = _free_port()
    url = f"http://{host}:{port}"

    print(f"分布拟合工具启动中...")
    print(f"浏览器访问: {url}")

    def _open():
        import time
        time.sleep(1.5)
        webbrowser.open(url)
    threading.Thread(target=_open, daemon=True).start()

    from waitress import serve
    serve(app.server, host=host, port=port, threads=6)
    print("服务器已关闭")


if __name__ == "__main__":
    main()
