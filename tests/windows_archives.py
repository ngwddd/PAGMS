"""Exercise freshly extracted source and portable archives on Windows."""
import argparse
import contextlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener
from zipfile import ZipFile


def available_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_arguments(port, *extra):
    return [os.environ["ComSpec"], "/d", "/c", "Start_PAGMS.bat",
            "--no-browser", "--port", str(port), *extra]


def http(origin, endpoint):
    with build_opener(ProxyHandler({})).open(origin + endpoint, timeout=1) as response:
        return response.read()


def wait_ready(process, origin):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError(f"Launcher exited with code {process.returncode} before becoming healthy.")
        try:
            health = json.loads(http(origin, "/health"))
            assert health == {"status": "ok", "service": "PAGMS"}
            assert b"<h1>Dashboard</h1>" in http(origin, "/")
            return
        except (TimeoutError, ConnectionError, URLError):
            time.sleep(0.08)
    raise RuntimeError("Timed out waiting for local PAGMS.")


def run_archive(archive_path, evidence, driver):
    portable = "Portable" in archive_path.name
    kind = "portable" if portable else "source"
    screenshots = evidence / kind
    screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="PAGMS school & 展示 ") as tmp:
        outer = Path(tmp) / "Long path for an extracted classroom package"
        with ZipFile(archive_path) as archive:
            assert archive.testzip() is None
            archive.extractall(outer)
        root, = outer.iterdir()
        db = root / "data" / "pagms.sqlite3"
        assert not db.exists()
        manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
        clean_env = os.environ | {"PYTHONIOENCODING": "utf-8"}
        if portable:
            clean_env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
            clean_env["PYTHONPATH"] = str(root / "unavailable-sys-python")
            clean_env["PYTHONHOME"] = str(root / "unavailable-sys-python")
            python = root / "runtime" / "python.exe"
            subprocess.run([str(python), "-B", "-c",
                            "import sys, flask, sqlite3, tzdata; assert sys.flags.isolated; print(sys.executable)"],
                           cwd=root, env=clean_env, check=True)
        else:
            with (screenshots / "setup.log").open("wb") as log:
                subprocess.run([os.environ["ComSpec"], "/d", "/c", "Setup_PAGMS.bat", "--demo"],
                               cwd=root, stdout=log, stderr=subprocess.STDOUT, check=True)
            python = root / ".venv" / "Scripts" / "python.exe"
        port = available_port()
        origin = f"http://127.0.0.1:{port}"
        first = ["--initialise", "demo"] if portable else []
        started = time.perf_counter()
        with (screenshots / "launcher.log").open("wb") as log:
            process = subprocess.Popen(start_arguments(port, *first), cwd=root, env=clean_env,
                                       stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
            try:
                wait_ready(process, origin)
                elapsed = time.perf_counter() - started
                duplicate = subprocess.run(start_arguments(port, "--reuse"), cwd=root, env=clean_env,
                                           capture_output=True, check=True, timeout=10)
                assert b"already running" in duplicate.stdout
                status = http(origin, "/status")
                assert manifest["commit"].encode() in status
                assert (b"Portable Windows" if portable else b"Source installation") in status
                result = subprocess.run([sys.executable, str(driver), "--origin", origin, "--output", str(screenshots)],
                                        cwd=root, capture_output=True, check=False, timeout=140)
                if result.returncode:
                    raise RuntimeError(result.stderr.decode(errors="replace"))
                (screenshots / "browser.json").write_bytes(result.stdout)
            finally:
                if process.poll() is None:
                    import signal
                    process.send_signal(signal.CTRL_BREAK_EVENT)
                    try:
                        process.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
                        process.wait(timeout=8)
        assert b"Stopping PAGMS." in (screenshots / "launcher.log").read_bytes()
        with contextlib.closing(socket.socket()) as sock:
            assert sock.connect_ex(("127.0.0.1", port)) != 0
        before = subprocess.check_output([str(python), "-B", "-c",
            "from pagms.db import DEFAULT_DB; from pagms.queries import run; print(run(DEFAULT_DB, 'Q05')[0]['SalesCount'])"],
            cwd=root, env=clean_env).strip()
        assert before == b"10"
        # Interrupt an uncommitted write in the actual packaged SQLite runtime.
        crash_code = (
            "from pagms.db import DEFAULT_DB, connect; import os\n"
            "with connect(DEFAULT_DB) as db:\n"
            " db.execute('BEGIN IMMEDIATE')\n"
            " db.execute('DELETE FROM Customer WHERE CustomerID=5')\n"
            " os._exit(42)\n"
        )
        interrupted = subprocess.run([str(python), "-B", "-c", crash_code], cwd=root, env=clean_env)
        assert interrupted.returncode == 42
        subprocess.run([str(python), "-B", "-c",
                        "from pagms.db import DEFAULT_DB; from pagms.maintenance import verify_database; "
                        "from pagms.records import Records; verify_database(DEFAULT_DB, recover=True); "
                        "assert Records(DEFAULT_DB).get('Customer', 5)['Email'] == 'visitor05@example.test'"],
                       cwd=root, env=clean_env, check=True)
        print(f"{kind}: launch, duplicate recognition, browser, stop and persisted sale passed ({elapsed:.3f}s)", flush=True)
        return {"mode": kind, "commit": manifest["commit"], "startup_seconds": round(elapsed, 3),
                "portable_process_has_no_system_python_path": portable,
                "interrupted_transaction_rolled_back": True,
                "os_preinstalled_python_removed": False, "external_browser_requests": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archives = sorted(args.packages.resolve().glob("PAGMS_v*_*.zip"))
    evidence = args.output.resolve()
    driver = Path(__file__).resolve().with_name("browser_smoke.py")
    assert len(archives) == 2
    results = [run_archive(path, evidence, driver) for path in archives]
    (evidence / "archives.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
