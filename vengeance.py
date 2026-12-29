"""Desktop mode and menu layout for Vengeance, Steam build 22944017 only.

The caller checks the entire input and output SHA-256. The small routines below
are our own layout code, assembled at fixed game-relative addresses. There are
no game asset files, DLLs, or pre-patched executables in this repository.
"""
import struct

BACKGROUND = """
sub rsp,0x38
 call 0x49b818
 mov [rsp+0x20],rax
 call 0x491f68
 mov rcx,rax
 call 0x492208
 movss xmm1,[rax]
 divss xmm1,[rax+4]
 mov rax,[rsp+0x20]
 mov edx,0x3fe38e39
 movd xmm2,edx
 divss xmm1,xmm2
 mov edx,0x3f800000
 movd xmm2,edx
 maxss xmm1,xmm2
 mov rcx,rax
 mov rdx,[rax]
 call [rdx+0x80]
 mov rax,[rsp+0x20]
 add rsp,0x38
 ret
"""

MONITOR = """
mov rcx,[rdi+0x40]
 mov qword ptr [rdi+0x40],0
 mov dword ptr [rdi+0xc],0
 ret
"""

FLOOR = """
sub rsp,0x38
 movss [rsp+0x20],xmm0
 movss [rsp+0x24],xmm1
 call 0x491f68
 mov rcx,rax
 call 0x492208
 movss xmm1,[rax]
 divss xmm1,[rax+4]
 mov edx,0x3fe38e39
 movd xmm2,edx
 divss xmm1,xmm2
 movss xmm2,[rsp+0x24]
 maxss xmm1,xmm2
 movss xmm0,[rsp+0x20]
 add rsp,0x38
 jmp 0x4c3d58
"""

# This edition's .text section begins at RVA 0x1000, file offset 0x400.
# The two background calls use the same code at distinct addresses.
ROUTINES = (
    (0x39ED08, BACKGROUND),
    (0x39EF0C, BACKGROUND),
    (0x482857, MONITOR),
    (0x3A06ED, FLOOR),
)
LAYOUT_RVA = 0x771A10

# Preassembled from ROUTINES so end users need only Python. See the optional test.
ENCODED = (
    bytes.fromhex(
        "4883ec38e8ff9dd2ff4889442420e84505d2ff4889c1e8dd07d2fff30f1008f3"
        "0f5e4804488b442420ba398ee33f660f6ed2f30f5ecaba0000803f660f6ed2f3"
        "0f5fca4889c1488b10ff9280000000488b4424204883c438c3"
    ),
    bytes.fromhex(
        "4883ec38e8a69dd2ff4889442420e8ec04d2ff4889c1e88407d2fff30f1008f3"
        "0f5e4804488b442420ba398ee33f660f6ed2f30f5ecaba0000803f660f6ed2f3"
        "0f5fca4889c1488b10ff9280000000488b4424204883c438c3"
    ),
    bytes.fromhex(
        "488b4f4048c7474000000000c7470c00000000c3"
    ),
    bytes.fromhex(
        "4883ec38f30f11442420f30f114c2424e87d04d2ff4889c1e81507d2fff30f10"
        "08f30f5e4804ba398ee33f660f6ed2f30f5ecaf30f10542424f30f5fcaf30f10"
        "4424204883c438e93622d5ff"
    ),
)


def patch(path):
    """Edit only the staging copy of the recognized Vengeance executable."""
    data = bytearray(path.read_bytes())
    if len(data) != 13_182_464 or data[0x238:0x240] != b".text\0\0\0":
        raise ValueError("Unexpected Vengeance executable layout")

    # The upper limit is in .rdata. The other changes are in .text.
    struct.pack_into("<f", data, 0x775468, 32 / 9)
    # Keep the monitor-sized popup without a mode change, minimize or topmost flag.
    data[0x4822DF:0x4822E4] = b"\x90" * 5
    data[0x4832E3] = 0xEB
    data[0x481C77] = 0xFE
    data[0x481C5C:0x481C60] = b"\x90" * 4

    cursor = LAYOUT_RVA
    for (site, _), code in zip(ROUTINES, ENCODED, strict=True):
        begin = cursor - 0xC00
        end = begin + len(code)
        if end > 0x771000 or any(data[begin:end]):
            raise ValueError("Unexpected layout padding")
        data[begin:end] = code
        struct.pack_into("<Bi", data, site - 0xC00, 0xE8, cursor - site - 5)
        cursor += len(code)
    struct.pack_into("<I", data, 0x240, cursor - 0x1000)
    path.write_bytes(data)
