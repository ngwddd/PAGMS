import argparse
import http.client
import json
import os
import signal
import secrets
import socket
import sqlite3
import sys
import threading
import webbrowser
from pathlib import Path
from time import sleep

from werkzeug.serving import make_server

from pagms.db import DEFAULT_DB, Conflict, DataError, PagmsError, connect, write_transaction
from pagms.build_info import run_mode
from pagms.maintenance import maintenance_lock, verify_database
from pagms.web import create_app
from scripts.initialise import initialise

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


def check_ready(port, token):
    connection = http.client.HTTPConnection(HOST, port, timeout=5)
    try:
        connection.request("GET", "/health", headers={"X-PAGMS-Instance": token})
        response = connection.getresponse()
        if (response.status != 200 or response.getheader("X-PAGMS-Instance") != token
                or json.loads(response.read()) != {"status": "ok", "service": "PAGMS"}):
            raise DataError("PAGMS failed its health check.")
        connection.request("GET", "/")
        response = connection.getresponse()
        response.read()
        if response.status != 200:
            raise DataError("PAGMS did not load its dashboard.")
    finally:
        connection.close()


def serve(path, port, browser, first_run=None, allow_existing=False, *, controller=None):
    state = path.with_suffix(path.suffix + ".instance")
    if path == DEFAULT_DB.resolve():
        path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() and (first_run or (browser and path == DEFAULT_DB.resolve())):
        if not first_run:
            print("D: Demonstration database with fictional records. E: Empty database.")
            first_run = {"d": "demo", "e": "empty"}.get(input("Choose D or E (Enter cancels): ").strip().lower())
            if not first_run:
                return
        print("[2/4] Initialising the database...", flush=True)
        try:
            initialise(path, demo=first_run == "demo")
        except Conflict:
            for _ in range(20):
                if path.is_file():
                    break
                sleep(0.15)
            if not path.is_file():
                raise
    if not path.is_file():
        raise DataError("Database not found. Run Setup_PAGMS.bat or scripts.create_database first.")
    try:
        with maintenance_lock(path):
            run_server(path, port, browser, state, controller=controller)
    except Conflict:
        if not allow_existing:
            raise
        # A competing launch may still be verifying the database.
        for _ in range(20):
            try:
                saved = json.loads(state.read_text(encoding="utf-8"))
                check_ready(saved["port"], saved["token"])
            except (OSError, ValueError, KeyError, DataError, http.client.HTTPException):
                sleep(0.15)
            else:
                url = f"http://{HOST}:{saved['port']}/"
                print(f"PAGMS is already running at {url}", flush=True)
                if browser:
                    webbrowser.open(url)
                return
        raise


def run_server(path, port, browser, state, *, controller=None):
    print("[2/4] Checking the database and write access...", flush=True)
    stage = "database check"
    try:
        verify_database(path, recover=True)
        with connect(path) as db, write_transaction(db):
            # An actual header write detects a read-only file or directory.
            db.execute("PRAGMA user_version = " + str(db.execute("PRAGMA user_version").fetchone()[0]))
        stage = "opening the local listener"
        print(f"[3/4] Opening the local listener on {HOST}:{port}...", flush=True)
        with listening_socket(port) as listener:
            token = secrets.token_hex(32)
            app = create_app(path, secret=os.environ.get("PAGMS_SESSION_SECRET"),
                             instance_token=token, runtime="Windows EXE" if controller else run_mode())
            server = make_server(HOST, port, app, threaded=True, fd=listener.fileno())
            server.daemon_threads = False
            thread = threading.Thread(target=server.serve_forever, name="pagms-http")
            thread.start()
            url = f"http://{HOST}:{port}/"
            try:
                stage = "HTTP health check"
                print("[4/4] Checking service identity and the dashboard...", flush=True)
                check_ready(port, token)
                if controller:
                    controller(port, token, thread)
                    return
                with state.open("w", encoding="utf-8") as stream:
                    json.dump({"port": port, "token": token}, stream)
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
                state.unlink(missing_ok=True)
    except sqlite3.Error:
        raise DataError("The database is not writable. Use a writable folder, or stop the program locking the database.") from None
    except OSError:
        raise DataError(f"PAGMS failed during the {stage}. Check write access and the local port.") from None


def main():
    parser = argparse.ArgumentParser(description="Start PAGMS on the local loopback address.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--initialise", choices=("demo", "empty"))
    parser.add_argument("--reuse", action="store_true", help="Use a verified instance already running for this database.")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port from 1 to 65535.")
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, signal.default_int_handler)
    try:
        serve(args.db.resolve(), args.port, not args.no_browser, args.initialise,
              args.reuse or not args.no_browser)
    except (OSError, EOFError) as error:
        print("PAGMS cannot initialise this location. Choose a writable folder on a local Windows drive.", file=sys.stderr)
        return 1
    except PagmsError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
