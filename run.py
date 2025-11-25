from app import create_app
import os
import socket
import sys


def find_free_port(preferred=[5000, 5001]):
    for p in preferred:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", p))
                return p
            except OSError:
                pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", 0))
        return s.getsockname()[1]


app = create_app()

if __name__ == "__main__":
    if "RAILWAY_STATIC_URL" in os.environ or "PORT" in os.environ:
        # Running on Railway
        port = int(os.environ.get("PORT", 5000))
    elif len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except:
            port = find_free_port()
    else:
        port = find_free_port()

    print(f"🚀 Server läuft auf http://localhost:{port}")
    app.run(host="0.0.0.0", port=port)
