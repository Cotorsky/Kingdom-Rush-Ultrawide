"""Build the single Windows x64 download from a clean checkout."""
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import vengeance_controller
from installer import VERSION

ROOT = Path(__file__).resolve().parent
NAME = "Kingdom-Rush-Ultrawide-Setup"


def icon():
    """Draw our two-tone tower icon as an RGBA PNG inside an ICO."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))

    def pixel(x, y):
        if max(0, abs(x - 31.5) - 20)**2 + max(0, abs(y - 31.5) - 20)**2 > 132:
            return "00000000"
        if 14 <= x < 50 and 19 <= y < 29 and (y >= 25 or (x - 14) % 14 < 8):
            return "ffcc70ff"
        if 18 <= x < 46 and 29 <= y < 48 or 14 <= x < 50 and 47 <= y < 51:
            if not (27 <= x < 37 and (y >= 40 or (x - 32)**2 + (y - 40)**2 <= 24)):
                return "ffcc70ff"
        if 31 <= x < 33 and 7 <= y < 20 or 32 <= x < 44 and 7 <= y < 13:
            return "56dcc4ff"
        return "132235ff"

    raw = b"".join(b"\0" + bytes.fromhex("".join(pixel(x, y) for x in range(64)))
                   for y in range(64))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return struct.pack("<HHHBBBBHHII", 0, 1, 1, 64, 64, 0, 0, 1, 32, len(png), 22) + png


def main():
    if sys.platform != "win32" or struct.calcsize("P") != 8:
        raise SystemExit("Build with 64-bit Python on Windows.")
    out = ROOT / "dist"
    with tempfile.TemporaryDirectory(prefix="kr-build-") as directory:
        tmp = Path(directory)
        edits = tmp / "controller.json"
        edits.write_text(json.dumps(vengeance_controller.compile_edits()), "ascii")
        logo = tmp / "tower.ico"
        logo.write_bytes(icon())
        base = Path(sys.base_prefix)
        notices = tmp / "notices.txt"
        notices.write_text("\n\n".join(p.read_text("utf-8", errors="replace") for p in (
            base / "LICENSE.txt", base / "tcl/tk8.6/license.terms")), "utf-8")
        version = tmp / "version.txt"
        numbers = (*map(int, VERSION.split(".")), 0)
        version.write_text(f"""VSVersionInfo(
          ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=63,
              flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
          kids=[StringFileInfo([StringTable('040904B0', [
              StringStruct('FileDescription', 'Kingdom Rush Ultrawide Installer'),
              StringStruct('FileVersion', '{VERSION}'),
              StringStruct('ProductName', 'Kingdom Rush Ultrawide'),
              StringStruct('ProductVersion', '{VERSION}'),
              StringStruct('OriginalFilename', '{NAME}.exe')])]),
              VarFileInfo([VarStruct('Translation', [1033,1200])])])""", "ascii")
        args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--noupx",
                "--windowed", "--onefile", "--name", NAME, "--icon", str(logo),
                "--version-file", str(version), "--distpath", str(out),
                "--workpath", str(tmp / "work"), "--specpath", str(tmp)]
        for mod in ("ziglang", "keystone", "pefile"):
            args.extend(["--exclude-module", mod])
        for file in (edits, logo, notices, ROOT / "builds.json"):
            args.extend(["--add-data", f"{file};."])
        for file in sorted((ROOT / "lua").glob("*.lua")):
            args.extend(["--add-data", f"{file};lua"])
        subprocess.run([*args, str(ROOT / "installer.py")], cwd=ROOT, check=True)
    exe = out / (NAME + ".exe")
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    print(digest, exe)
    exe.with_suffix(".exe.sha256").write_text(f"{digest}  {exe.name}\n", "ascii")


if __name__ == "__main__":
    main()
