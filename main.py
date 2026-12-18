from config import HOST, PORT
from server.tcp_server import serve

if __name__ == "__main__":
    print(f"访问 http://{HOST}:{PORT}/  按 Ctrl+C 停止", flush=True)
    try:
        serve()
    except KeyboardInterrupt:
        print("服务器已停止")
