"""Build the optional Vengeance gamepad layer for Steam build 22944017.

All code is built from the files in native/. The game is never executed by the
builder. Only the version-checked staging copy may be passed to patch().
"""
from pathlib import Path
import json
import sys
import shutil
import struct
import subprocess
import tempfile

SRC = Path(__file__).resolve().parent / "native"
PAD_RVA = 0xCA1000


def build(folder):
    try:
        import pefile
        import ziglang
        from keystone import Ks, KS_ARCH_X86, KS_MODE_64
    except ImportError as error:
        raise RuntimeError(
            "Vengeance controller support needs the optional build tools. "
            "Run: python -m pip install -r requirements-vengeance.txt"
        ) from error
    zig = Path(ziglang.__file__).parent / "zig.exe"
    for file in ("scene.c", "hud.c", "pad.c", "labels.h"):
        shutil.copyfile(SRC / file, folder / file)

    def run(*args):
        subprocess.run([str(zig), *args], cwd=folder, check=True)

    run("cc", "-target", "x86_64-windows-gnu", "-std=c11", "-Os",
        "-ffreestanding", "-fno-stack-protector", "-mno-stack-arg-probe",
        "-fno-asynchronous-unwind-tables", "-fno-builtin", "-c", "scene.c",
        "-o", "scene.obj")
    run("lld-link", "/dll", "/noentry", "/nodefaultlib", "/fixed",
        "/merge:.rdata=.text", "/out:layout.dll", "scene.obj")
    module = pefile.PE(data=(folder / "layout.dll").read_bytes())
    if (hasattr(module, "DIRECTORY_ENTRY_BASERELOC")
            or hasattr(module, "DIRECTORY_ENTRY_IMPORT")
            or len(module.sections) != 3):
        raise ValueError("Unexpected controller build")
    asm = Ks(KS_ARCH_X86, KS_MODE_64)
    return module, asm


FILE_SIZE = 0xC92600


def compile_edits():
    """Build only our own changes. No Steam files are used at build time."""
    with tempfile.TemporaryDirectory(prefix="kr-layout-") as temp:
        module, assembler = build(Path(temp))
    edits = []

    def write(offset, data):
        edits.append((offset, data.hex()))

    def pack(fmt, offset, *values):
        write(offset, struct.pack(fmt, *values))

    def encode(source, address):
        return bytes(assembler.asm(source, address)[0])

    def call(site, address):
        idx = site - 0xC00  # This build's .text file offset relative to RVA.
        write(idx, encode(f"call {address}", site))

    # Preserve the original GLFW input paths except for the specific call sites
    # for controller axes, buttons and the per-frame HUD.
    code = bytearray()
    for routine in (SRC / "controller.asm").read_text("ascii").split("###")[1:]:
        header, source = routine.strip().split("\n", 1)
        name = header.split()[0]
        if name == "launcher" and len(code) != 0xA4:
            raise ValueError("Launcher offset changed")
        if name == "ps_axes" and len(code) != 0x2B7:
            raise ValueError("Axis offset changed")
        code += encode(source.replace("GET_BUTTONS", hex(PAD_RVA)), PAD_RVA + len(code))
    if len(code) > 0x580:
        raise ValueError("Controller routines exceed reserved space")

    symbols = {s.name: PAD_RVA + s.address for s in module.DIRECTORY_ENTRY_EXPORT.symbols}
    call(0x49A77A, symbols[b"buttons"])
    call(0x49A7DB, symbols[b"axes"])
    call(0x4886E2, PAD_RVA + 0x580)
    write(0x487AE7, b"\x90\x90")
    frame = encode(f"""
        sub rsp, 0x28
        lea rcx, [rip - {PAD_RVA + 0x580 + 11}]
        mov rdx, rdi
        call {symbols[b'frame']}
        add rsp, 0x28
        jmp {PAD_RVA + 0xA4}
    """, PAD_RVA + 0x580)
    code = code.ljust(0x580, b"\0") + frame
    text, data = module.sections[:2]
    if (text.VirtualAddress != 4096 or not text.Name.startswith(b".text")
            or not data.Name.startswith(b".data") or data.SizeOfRawData):
        raise ValueError("Unexpected HUD linker layout")

    # Build-specific section headers. Controller state is writable, never executable.
    pack("<I", 0x290, 0x8DB00)
    pack("<H", 0x136, 10)
    pack("<I", 0x180, PAD_RVA + module.OPTIONAL_HEADER.SizeOfImage)
    pack("<8sIIIIIIHHI", 888, b".krpad", 4096 + text.Misc_VirtualSize,
                     PAD_RVA, 4096 + text.SizeOfRawData, FILE_SIZE, 0, 0, 0, 0, 0x60000020)
    pack("<8sIIIIIIHHI", 928, b".krui", data.Misc_VirtualSize,
                     PAD_RVA + data.VirtualAddress, 0, 0, 0, 0, 0, 0, 0xC0000040)
    write(FILE_SIZE, code.ljust(4096, b"\0") + text.get_data())
    return edits


def patch(path):
    """Preserve either the stock display or the optional ultrawide layout."""
    raw = bytearray(path.read_bytes())
    if len(raw) != FILE_SIZE or raw[0x238:0x240] != b".text\0\0\0":
        raise ValueError("Unexpected Vengeance build")
    if getattr(sys, "frozen", False):
        edits = json.loads((SRC.parent / "controller.json").read_text("ascii"))
    else:
        edits = compile_edits()
    for offset, encoded in edits:
        data = bytes.fromhex(encoded)
        raw[offset:offset + len(data)] = data
    path.write_bytes(raw)
