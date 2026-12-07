import argparse
import http.client
import json
import os
import signal
import socket
import sys
import threading
import webbrowser
from pathlib import Path

from werkzeug.serving import make_server

from pagms.db import DEFAULT_DB, DataError, PagmsError
from pagms.maintenance import maintenance_lock, verify_database
from pagms.web import create_app

HOST = "127.0.0.1"


def listening_socket(port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name == "nt":
            server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, port))
        server.listen(128)
        return server
    except OSError:
        server.close()
        raise DataError(f"Port {port} is unavailable. Close the program using it or choose another port.") from None


def check_ready(port):
    connection = http.client.HTTPConnection(HOST, port, timeout=5)
    try:
        connection.request("GET", "/health")
        response = connection.getresponse()
        if response.status != 200 or json.loads(response.read()) != {"status": "ok", "service": "PAGMS"}:
            raise DataError("PAGMS failed its health check.")
        connection.request("GET", "/")
        response = connection.getresponse()
        response.read()
        if response.status != 200:
            raise DataError("PAGMS did not load its dashboard.")
    finally:
        connection.close()


def serve(path, port, browser):
    if not path.is_file():
        raise DataError("Database not found. Run Setup_PAGMS.bat or scripts.create_database first.")
    with maintenance_lock(path):
        verify_database(path)
        with listening_socket(port) as listener:
            app = create_app(path, secret=os.environ.get("PAGMS_SESSION_SECRET"))
            server = make_server(HOST, port, app, threaded=True, fd=listener.fileno())
            server.daemon_threads = False
            thread = threading.Thread(target=server.serve_forever, name="pagms-http")
            thread.start()
            url = f"http://{HOST}:{port}/"
            try:
                check_ready(port)
                print(f"PAGMS ready at {url} (health 200). Press Ctrl+C to stop.", flush=True)
                if browser and not webbrowser.open(url):
                    print(f"Open {url} in a browser.", flush=True)
                while thread.is_alive():
                    thread.join(timeout=0.25)
            except KeyboardInterrupt:
                print("\nStopping PAGMS.", flush=True)
            except (OSError, ValueError, http.client.HTTPException) as error:
                raise DataError("PAGMS could not complete its local health check.") from error
            finally:
                if thread.is_alive():
                    server.shutdown()
                thread.join()
                server.server_close()


def main():
    parser = argparse.ArgumentParser(description="Start PAGMS on the local loopback address.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535.")
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, signal.default_int_handler)
    try:
        serve(args.db.resolve(), args.port, not args.no_browser)
    except PagmsError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
