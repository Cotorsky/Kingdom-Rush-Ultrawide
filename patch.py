"""Install or restore an exact, supported Windows Steam build."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from zipfile import BadZipFile

import love_patch
import vengeance
import vengeance_controller

ROOT = Path(__file__).resolve().parent
BUILDS = json.loads((ROOT / "builds.json").read_text(encoding="utf-8"))
MODES = ("original", "ultrawide", "controller", "both")
BACKUP_SUFFIX = ".krultra.bak"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def library_paths(vdf):
    for item in re.findall(r'^\s*"path"\s*"([^"]+)"', vdf, re.M):
        yield Path(item.replace("\\\\", "\\"))


def steam_roots():
    if sys.platform != "win32":
        return []
    import winreg
    roots = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
    except OSError:
        pass
    if os.environ.get("ProgramFiles(x86)"):
        roots.append(Path(os.environ["ProgramFiles(x86)"]) / "Steam")
    for directory in list(roots):
        vdf = directory / "steamapps" / "libraryfolders.vdf"
        try:
            roots.extend(library_paths(vdf.read_text(encoding="utf-8-sig")))
        except (OSError, UnicodeError):
            continue
    return list(dict.fromkeys((p / "steamapps" / "common").resolve() for p in roots))


def locate(selected, common=None):
    roots = [common.resolve()] if common else steam_roots()
    result = {}
    for key in selected or BUILDS:
        name = BUILDS[key]["name"]
        candidates = [p / name / (name + ".exe") for p in roots]
        found = [p for p in candidates if p.is_file()]
        if len(found) > 1:
            raise ValueError(f"Multiple copies of {name}. Choose one with --common.")
        if not found:
            if selected:
                raise ValueError(f"Not found: {name}. Check --common.")
            continue
        result[key] = found[0]
    if not result:
        raise ValueError("No games found. Pass --common pointing to steamapps/common.")
    return result


def identify(path, build):
    digest = sha(path)
    return next((mode for mode in MODES if build[mode] == digest), "unknown")


def backup_for(path):
    return path.with_name(path.name + BACKUP_SUFFIX)


def temporary(stack, directory):
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".krultra-", delete=False) as f:
        tmp = Path(f.name)
    stack.callback(tmp.unlink, missing_ok=True)
    return tmp


def build_copy(path, key, mode):
    if mode == "original":
        return
    wide = mode in ("ultrawide", "both")
    pad = mode in ("controller", "both")
    if key == "vengeance":
        if wide:
            vengeance.patch(path)
        if pad:
            vengeance_controller.patch(path)
    else:
        love_patch.patch(path, key, wide, pad)


def prepare(stack, key, exe, target, originals=None):
    build = BUILDS[key]
    if exe.is_symlink():
        raise ValueError(f"Refusing linked executable: {exe}")
    current = identify(exe, build)
    if current == "unknown":
        raise ValueError(f"{key}: unsupported build or another mod. File left untouched.")
    if current == target:
        print(f"{key}: already {target}")
        return None

    backup = backup_for(exe)
    if backup.is_symlink():
        raise ValueError(f"Refusing linked backup: {backup}")
    if backup.exists():
        source = backup
    elif current == "original":
        source = exe
    elif originals:
        source = originals / (exe.name + ".bak")
    else:
        raise ValueError(f"Original missing: {backup}. See --originals or restore via Steam.")

    staged = temporary(stack, exe.parent)
    shutil.copyfile(source, staged)
    if sha(staged) != build["original"]:
        raise ValueError(f"{key}: original or backup hash mismatch")
    build_copy(staged, key, target)
    if sha(staged) != build[target]:
        raise ValueError(f"{key}: output mismatch. Check the documented Python/tool versions.")
    shutil.copymode(exe, staged)
    return key, exe, current, source, staged


def install(games, target, originals=None):
    install_profiles({key: (path, target) for key, path in games.items()}, originals)


def install_profiles(profiles, originals=None, progress=None):
    if any(mode not in MODES for _, mode in profiles.values()):
        raise ValueError("Unknown target")
    with ExitStack() as stack:
        # Validate and build every selected game before replacing any executable.
        plans = []
        for key, (exe, target) in profiles.items():
            if progress:
                progress("prepare", key)
            plan = prepare(stack, key, exe, target, originals)
            if plan:
                plans.append((target, plan))
        for target, plan in plans:
            key, exe, current, source, staged = plan
            if progress:
                progress("apply", key)
            build = BUILDS[key]
            backup = backup_for(exe)
            if not backup.exists() and target != "original":
                tmp = temporary(stack, exe.parent)
                shutil.copy2(source, tmp)
                if sha(tmp) != build["original"]:
                    raise ValueError(f"{key}: original changed during backup")
                # Never overwrite an existing backup. NTFS supports this atomic link.
                os.link(tmp, backup)
            if target != "original" and sha(backup) != build["original"]:
                raise ValueError(f"{key}: backup changed")
            if sha(exe) != build[current]:
                raise ValueError(f"{key}: file changed during installation")
            os.replace(staged, exe)
            if sha(exe) != build[target]:
                raise ValueError(f"{key}: verification failed after replacement")
            print(f"{key}: {current} -> {target} (SHA-256 verified)", flush=True)


def window_size(value):
    cfg = Path(os.environ["LOCALAPPDATA"]) / "KR-Trilogy-Window.txt"
    if value == "reset":
        cfg.unlink(missing_ok=True)
        return
    match = re.fullmatch(r"([0-9]{3,5})[xX×]([0-9]{3,5})", value.strip())
    if not match:
        raise ValueError("Use WIDTHxHEIGHT, e.g. 1536x648 or reset")
    w, h = map(int, match.groups())
    if w < 640 or h < 480 or not 4/3 <= w/h <= 32/9:
        raise ValueError("Minimum 640x480. Aspect ratio must be between 4:3 and 32:9.")
    cfg.write_text(f"{w}x{h}", encoding="ascii")
    print(f"Added {w}x{h}. Restart and select it in windowed mode.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("status", "install", "restore"):
        sub = actions.add_parser(action)
        sub.add_argument("--common", type=Path, help="Steam library's steamapps/common folder")
        sub.add_argument("--game", action="append", choices=BUILDS, help="Repeat for several games")
        if action != "status":
            sub.add_argument("--originals", type=Path, help="Existing folder of verified <game>.exe.bak files")
        if action == "install":
            sub.add_argument("--ultrawide", action="store_true")
            sub.add_argument("--controller", action="store_true")
    actions.add_parser("window").add_argument("size", help="1536x648 or reset")
    args = parser.parse_args()
    if args.action == "window":
        window_size(args.size)
        return
    if args.action == "install" and not (args.ultrawide or args.controller):
        parser.error("Choose --ultrawide, --controller or both flags.")
    games = locate(args.game, args.common)
    if args.action == "status":
        for key, exe in games.items():
            print(f"{key}: {identify(exe, BUILDS[key])} | {exe}")
        return
    target = "original"
    if args.action == "install":
        target = "both" if args.ultrawide and args.controller else (
            "ultrawide" if args.ultrawide else "controller")
    install(games, target, args.originals)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, BadZipFile,
            subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped: {error}")
