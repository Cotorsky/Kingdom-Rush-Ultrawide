"""Build the L?VE wrapper from source and the user's own fused executable."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

LUA = Path(__file__).resolve().parent / "lua"
SETTINGS = "all-desktop/screen_settings.lua"
# LuaJIT numeric constants in the desktop launcher's resolution filter.
OLD = bytes.fromhex("b99c8ec703c7e3f1ff03abd5aad50ad5aad5ff03")
NEW = bytes.fromhex("b99c8ec703c7e3b18004abd5aad50ad5aad5ff03")


def read(name):
    return (LUA / f"{name}.lua").read_text(encoding="utf-8").rstrip() + "\n"


def wrapper(game, wide, controller):
    """Use explicit line endings for reproducible archives on Windows."""
    if not (wide or controller):
        raise ValueError("Select at least one feature")
    if wide:
        if game == "alliance":
            source = read("display") + "\n" + read("alliance")
        else:
            source = read("display") + "\n\n".join(
                read(part) for part in ("camera", "menus", "loading")
            )
    else:
        source = read("stock")
    data = source.replace("\n", "\r\n").encode()
    if controller:
        controls = read("controller")
        marker = "-- @alliance-only\n"
        prefix, rest = controls.split(marker)
        if game != "alliance":
            rest = rest.split("\n", 1)[1]
        controls = prefix + rest
        if not wide:
            # Do not install a camera or change the stock window mode.
            start = controls.index(" local function pan(")
            end = controls.index(" local function startPos(", start)
            controls = controls[:start] + " local function pan() end\n" + controls[end:]
            controls = controls.replace("local scrollVal=p.rt-p.lt", "local scrollVal=0")
        data += b"\n" + controls.replace("\n", "\r\n").encode()
    return data


def entry(name):
    meta = ZipInfo(name)
    meta.create_system = 0
    return meta


def patch(path, game, wide, controller):
    code = wrapper(game, wide, controller)
    with ZipFile(path, "a") as archive:
        main = archive.getinfo("main.lua")
        if "kr00.lua" in archive.namelist() or len(archive.namelist()) != len(archive.NameToInfo):
            raise ValueError("Unexpected or already modified L?VE archive")
        # The same-length rename keeps the original program and its offsets intact.
        offset = main.header_offset + 30
        archive.fp.seek(offset)
        if archive.fp.read(8) != b"main.lua":
            raise ValueError("Unexpected L?VE entry point")
        archive.fp.seek(offset)
        archive.fp.write(b"kr00.lua")
        main.filename = main.orig_filename = "kr00.lua"
        archive.NameToInfo["kr00.lua"] = archive.NameToInfo.pop("main.lua")
        if wide:
            settings = archive.read(SETTINGS)
            if settings.count(OLD) != 1:
                raise ValueError("Unrecognized launcher resolution filter")
            archive.filelist.remove(archive.NameToInfo.pop(SETTINGS))
            archive.writestr(entry(SETTINGS), settings.replace(OLD, NEW), ZIP_DEFLATED)
        archive.writestr(entry("main.lua"), code)
    with ZipFile(path) as archive:
        if archive.read("main.lua") != code:
            raise ValueError("Failed to verify controller/display wrapper")
