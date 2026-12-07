"""Flask routes, startup, and browser launch."""
import socket
import threading
import webbrowser

from flask import Flask, send_from_directory
from waitress import serve

import config

app = Flask(__name__, static_folder=None)
STATIC_DIR = config.resource_path("static")


@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/static/<path:name>")
def static_files(name):
    return send_from_directory(STATIC_DIR, name)


def free_port():
    with socket.socket() as s:
        s.bind((config.HOST, 0))
        return s.getsockname()[1]


def main():
    port = free_port()
    url = f"http://{config.HOST}:{port}/"
    print(f"HunarSetu is running at {url}", flush=True)
    print("Close this window to stop the app.", flush=True)
    threading.Timer(0.8, webbrowser.open, args=(url,)).start()
    serve(app, host=config.HOST, port=port, threads=4)


if __name__ == "__main__":
    main()
