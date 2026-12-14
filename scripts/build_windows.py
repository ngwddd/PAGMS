"""Build the Windows EXE and two fallback packages from a committed source tree."""
import argparse
import hashlib
import importlib.metadata
import io
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from pagms.db import ROOT
from scripts.build_exe import compile_launcher

EMBED_VERSION = "3.13.16"
EMBED_SHA256 = "97dae5274cc54867065e8d5a3226e48c35017ed332a0fdb0e27d5b5821961297"
EMBED_URL = f"https://www.python.org/ftp/python/{EMBED_VERSION}/python-{EMBED_VERSION}-embed-amd64.zip"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_zip(path, prefix, directory, version, revision, runtime):
    files = {}
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as archive:
        for item in sorted(directory.rglob("*")):
            if item.is_file() and "__pycache__" not in item.parts and item.suffix != ".pyc":
                name = (Path(prefix) / item.relative_to(directory)).as_posix()
                content = item.read_bytes()
                files[name] = {"sha256": digest(content), "bytes": len(content)}
                archive.writestr(name, content)
        archive.writestr(f"{prefix}/MANIFEST.json", json.dumps({
            "version": version, "commit": revision, "runtime": runtime, "files": files,
        }, indent=2) + "\n")
    with ZipFile(path) as archive:
        if archive.testzip() is not None or any(digest(archive.read(name)) != meta["sha256"] for name, meta in files.items()):
            raise RuntimeError(f"Archive check failed for {path.name}")


def portable_runtime(directory, requirements):
    runtime = directory / "runtime"
    with urllib.request.urlopen(EMBED_URL, timeout=45) as stream:
        source = stream.read()
    if digest(source) != EMBED_SHA256:
        raise RuntimeError("The Python embeddable archive SHA-256 does not match.")
    with ZipFile(io.BytesIO(source)) as archive:
        archive.extractall(runtime)
    packages = runtime / "packages"
    with tempfile.TemporaryDirectory(prefix="pagms-wheels-") as folder:
        pip = [sys.executable, "-m", "pip", "--disable-pip-version-check"]
        subprocess.run([*pip, "download", "--only-binary=:all:", "--platform", "win_amd64",
                        "--python-version", "3.13", "--implementation", "cp", "--abi", "cp313",
                        "-r", str(requirements), "-d", folder], check=True)
        wheels = {wheel.name: digest(wheel.read_bytes()) for wheel in Path(folder).glob("*.whl")}
        # Install by extracting these pinned wheels into the embedded runtime.
        # The requirements all use the wheel root; none have alternate .data layouts.
        for name in sorted(wheels):
            with ZipFile(Path(folder) / name) as archive:
                if any(part.split("/")[0].endswith(".data") for part in archive.namelist()):
                    raise RuntimeError(f"Unsupported wheel layout: {name}")
                archive.extractall(packages)
    for package in importlib.metadata.distributions(path=[str(packages)]):
        if not any("license" in str(file).casefold() or "copying" in str(file).casefold()
                   for file in package.files or ()):
            raise RuntimeError(f"Missing bundled licence for {package.metadata['Name']}")
    (runtime / "python313._pth").write_text("python313.zip\n.\npackages\n..\n", encoding="ascii")
    return {"python": EMBED_VERSION, "architecture": "Windows x64",
            "python_archive_sha256": EMBED_SHA256, "wheels": wheels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    target = options.output.resolve()
    target.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    source = subprocess.check_output(["git", "archive", "--format=zip", revision], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="pagms-build-") as temporary:
        directory = Path(temporary)
        with ZipFile(io.BytesIO(source)) as archive:
            archive.extractall(directory)
        version = (directory / "VERSION").read_text(encoding="utf-8").strip()
        prefix = f"PAGMS-v{version}"
        paths = [target / f"PAGMS_v{version}_{suffix}.zip" for suffix in ("Source", "Portable_Windows")]
        make_zip(paths[0], prefix, directory, version, revision, None)
        runtime = portable_runtime(directory, directory / "requirements.txt")
        make_zip(paths[1], prefix, directory, version, revision, runtime)
        paths.insert(0, compile_launcher(paths[1], directory, version))
        (target / "SHA256SUMS.txt").write_text("".join(
            f"{digest(path.read_bytes())}  {path.name}\n" for path in paths), encoding="ascii")
        print(f"Built PAGMS.exe and verified both PAGMS {version} archives from {revision}.")


if __name__ == "__main__":
    main()
