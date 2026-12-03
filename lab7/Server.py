import argparse
import socket
from pathlib import Path
from threading import Thread

from ServerWorker import ServerWorker


def serve(host, port, media_folder):
    with socket.create_server((host, port)) as listener:
        print(f"RTSP/TCP {host}:{listener.getsockname()[1]}", flush=True)
        while True:
            connection, peer = listener.accept()
            worker = ServerWorker(connection, peer[0], media_folder)
            Thread(target=worker.run, daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Учебный сервер RTSP и RTP")
    parser.add_argument("port", type=int)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    try:
        serve(args.host, args.port, Path(__file__).resolve().parent)
    except KeyboardInterrupt:
        pass

