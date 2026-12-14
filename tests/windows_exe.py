"""Drive the compiled Windows launcher in a disposable profile and exercise its service."""
import argparse
import ctypes as ct
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing, contextmanager, redirect_stdout
from ctypes import wintypes as wt
from pathlib import Path

from browser_smoke import run_browser
from windows_archives import available_port, http

ui = ct.windll.user32
callback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
ui.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ct.c_void_p]


def controls(pid):
    """Read only this test process's visible WinForms controls."""
    result = {}

    @callback
    def child(handle, _):
        if ui.IsWindowVisible(handle):
            label = ct.create_unicode_buffer(1024)
            ui.SendMessageTimeoutW(handle, 13, len(label), ct.addressof(label), 2, 500, None)
            if label.value:
                result[label.value] = handle
        return True

    @callback
    def window(handle, _):
        owner = wt.DWORD()
        ui.GetWindowThreadProcessId(handle, ct.byref(owner))
        if owner.value == pid:
            ui.EnumChildWindows(handle, child, 0)
        return True

    ui.EnumWindows(window, 0)
    return result


def wait(process, text, timeout=25):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        assert process.poll() is None, process.returncode
        view = controls(process.pid)
        if any(text in line for line in view):
            return view
        time.sleep(.08)
    raise AssertionError((text, list(view)))


def click(process, name):
    handle = wait(process, name)[name]
    assert ui.IsWindowEnabled(handle), name
    assert ui.PostMessageW(handle, 0xF5, 0, 0)  # BM_CLICK


@contextmanager
def launch(args, env):
    proc = subprocess.Popen(args, env=env, cwd=args[0].parent)
    try:
        yield proc
        click(proc, "Exit PAGMS")
        assert proc.wait(15) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def sales(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        return conn.execute("SELECT COUNT(*) FROM Sale").fetchone()[0]


def exercise(exe, home, output):
    port = available_port()
    args = [exe, "--acceptance", home, str(port)]
    origin = f"http://127.0.0.1:{port}"
    log = home / "launcher.log"
    db = home / "data/demo/pagms.sqlite3"
    env = os.environ | {"PATH": str(Path(os.environ["SystemRoot"]) / "System32"),
                        "PYTHONHOME": str(home / "absent"), "PYTHONPATH": str(home / "absent"),
                        "HTTP_PROXY": "http://127.0.0.1:1", "HTTPS_PROXY": "http://127.0.0.1:1"}
    started = time.perf_counter()
    with launch(args, env) as proc:
        wait(proc, "Demo Database  /  Running")
        elapsed = time.perf_counter() - started
        assert sales(db) == 9
        assert b"Windows EXE" in http(origin, "/status")
        print(f"First EXE launch in {elapsed:.3f}s", flush=True)
        version = (home / "app/1.0.5/VERSION")
        original = version.stat().st_mtime_ns
        assert subprocess.run(args, env=env, timeout=8).returncode == 0
        click(proc, "Create backup...")
        for _ in range(60):
            lines = log.read_text().splitlines()
            if sum(line.endswith(origin + "/") for line in lines) == 2 and any(
                    line.endswith(origin + "/status") for line in lines):
                break
            time.sleep(.1)
        else:
            raise AssertionError(lines)
        assert sales(db) == 9
        with (output / "edge.json").open("w", encoding="utf-8") as evidence, redirect_stdout(evidence):
            run_browser(origin, output)
        assert sales(db) == 10
        assert json.loads((output / "edge.json").read_text(encoding="utf-8"))["managed_backup"]
    with socket.socket() as sock:
        assert sock.connect_ex(("127.0.0.1", port)) != 0
    with launch(args, env) as proc:
        wait(proc, "Demo Database  /  Running")
        assert sales(db) == 10 and version.stat().st_mtime_ns == original
        # The browser test created a real snapshot. A later change must roll back.
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("INSERT INTO ArtType (TypeName) VALUES ('After backup')")
            conn.commit()
        click(proc, "Restore backup")
        click(proc, "Confirm restore")
        wait(proc, "Backup restored.")
        with closing(sqlite3.connect(db)) as conn:
            assert not conn.execute("SELECT 1 FROM ArtType WHERE TypeName='After backup'").fetchall()
        assert len(list((db.parent / "backups").glob("before-restore-*.sqlite3"))) == 1
        click(proc, "Switch to Empty Database")
        wait(proc, "Empty Database  /  Running")
        assert sales(home / "data/empty/pagms.sqlite3") == 0 and sales(db) == 10
    version.write_text("damaged", encoding="ascii")
    with launch(args, env) as proc:
        wait(proc, "Empty Database  /  Running")
        assert version.read_text().strip() == "1.0.5"
        click(proc, "Switch to Demo Database")
        wait(proc, "Demo Database  /  Running")
        assert sales(db) == 10
    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        conflict = occupied.getsockname()[1]
        with launch([*args[:-1], str(conflict)], env) as proc:
            wait(proc, f"Port {conflict} is in use.")
            assert f":{conflict}/" not in log.read_text()
    blocked = home.parent / "blocked"
    blocked.mkdir()
    (blocked / "app").write_bytes(b"blocked")
    with launch([exe, "--acceptance", blocked, str(port)], env) as proc:
        wait(proc, "Cannot unpack or verify")
        assert not (blocked / "data").exists()
    return {"exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
            "startup_seconds": round(elapsed, 3), "persistent_sale_count": sales(db),
            "duplicate_reopened": True, "verified_restore": True, "workspace_switch": True,
            "cached_runtime_reused_and_damage_repaired": True,
            "port_and_unpack_errors_visible": True, "system_python_on_path": False,
            "default_browser_dispatch": "suppressed for automation", "os_network_disabled": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    opts = parser.parse_args()
    output = opts.output.resolve() / "exe"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="PAGMS 展示 & ") as tmp:
        exe = Path(tmp) / "PAGMS.exe"
        shutil.copyfile(opts.packages / exe.name, exe)
        summary = exercise(exe, Path(tmp) / "user", output)
        (output / "launcher.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(summary)


if __name__ == "__main__":
    main()
