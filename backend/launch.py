"""Local-only demo launcher. Bind an available port before opening the browser."""
import socket
import webbrowser
import uvicorn
from demo import app

if __name__ == "__main__":
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 8126))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        sock.listen(128)
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/portal/?build=pip-wave"
        print("Temporary demo. Open", url, flush=True)
        webbrowser.open(url)
        uvicorn.Server(uvicorn.Config(app,host="127.0.0.1")).run(sockets=[sock])
