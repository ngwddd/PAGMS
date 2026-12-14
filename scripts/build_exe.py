"""Compile a Windows x64 WinForms host with a pinned, self-contained payload."""
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile


def icon():
    # Multi-resolution BGRA tile, following the existing navy PAGMS monogram.
    images = []
    for size in (16, 32, 48, 64, 128):
        pixels = bytearray()
        for row in reversed(range(size)):
            for col in range(size):
                x, y = (col + .5) * 32 / size, (row + .5) * 32 / size
                inside = max(0, abs(x - 16) - 10)**2 + max(0, abs(y - 16) - 10)**2 <= 36
                bowl = ((x - 17) / 7)**2 + ((y - 13) / 6)**2
                white = (9 <= x < 14 and 7 <= y < 25 or 7 <= x < 17 and (7 <= y < 10 or 22 <= y < 25)
                         or 12 <= x < 17 and 16 <= y < 19 or x >= 17 and .25 <= bowl <= 1)
                pixels.extend((255, 255, 255, 255) if white else (73, 49, 21, 255 if inside else 0))
        images.append((size, struct.pack("<IiiHH6I", 40, size, size * 2, 1, 32, 0, len(pixels), 0, 0, 0, 0)
                       + pixels + bytes((size + 31) // 32 * 4 * size)))
    offset = 6 + 16 * len(images)
    header = struct.pack("<HHH", 0, 1, len(images))
    for size, bitmap in images:
        header += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(bitmap), offset)
        offset += len(bitmap)
    return header + b"".join(content for _, content in images)


def compile_launcher(portable, source, version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected a three-part release version")
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    output = portable.parent / "PAGMS.exe"
    if output.exists():
        raise FileExistsError(output)
    prefix = f"PAGMS-v{version}/"
    with tempfile.TemporaryDirectory(prefix="pagms-csc-") as tmp, ZipFile(portable) as archive:
        build = Path(tmp)
        index = []
        manifest = json.loads(archive.read(prefix + "MANIFEST.json"))
        for name in archive.namelist():
            if not name.startswith(prefix):
                raise ValueError("Invalid package root")
            digest = hashlib.sha256(archive.read(name)).hexdigest()
            if name != prefix + "MANIFEST.json" and digest != manifest["files"][name]["sha256"]:
                raise ValueError("Manifest mismatch")
            index.append(f"{digest} {name[len(prefix):]}\n")
        (build / "inventory").write_bytes("".join(index).encode("utf-8"))
        (build / "pagms.ico").write_bytes(icon())
        (build / "Build.cs").write_text(f'''
using System.Reflection;
[assembly: AssemblyTitle("PAGMS")]
[assembly: AssemblyProduct("Perth Art Gallery Management System")]
[assembly: AssemblyVersion("{version}.0")]
[assembly: AssemblyFileVersion("{version}.0")]
static class Build {{
    public const string Version = "{version}";
    public const string Digest = "{hashlib.sha256(portable.read_bytes()).hexdigest()}";
}}
''', encoding="ascii")
        subprocess.run([str(compiler), "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                        "/r:System.IO.Compression.dll", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll",
                        "/win32icon:pagms.ico", "/resource:inventory,inventory", f"/resource:{portable},portable",
                        f"/out:{output}", "Build.cs", str(source / "launcher/Launcher.cs"),
                        str(source / "launcher/Payload.cs")], cwd=build, check=True)
    return output
