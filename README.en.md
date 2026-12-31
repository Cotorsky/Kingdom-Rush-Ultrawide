# Kingdom Rush Ultrawide

[简体中文](README.md) · Unofficial Windows x64 mod for Steam

This **resolution patch** adds widescreen, ultrawide and borderless fullscreen support to five Kingdom Rush games. The original trilogy and Alliance also support custom window resolutions. Install display and controller support separately or together. Launch from Steam as usual. No background remapper is required.

**[Download the standalone Windows x64 installer](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/releases/latest/download/Kingdom-Rush-Ultrawide-Setup.exe)** · [Release notes and SHA-256](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/releases/latest)

The single EXE includes the runtime and the Vengeance controller module. No separate Python installation or compiler is required.

| Game | CLI name | Reference Steam build |
| --- | --- | --- |
| Kingdom Rush | classic | 24662480 |
| Kingdom Rush Frontiers | frontiers | 24662442 |
| Kingdom Rush Origins | origins | 24662341 |
| Kingdom Rush Vengeance | vengeance | 22944017 |
| Kingdom Rush Alliance | alliance | 22337238 |

The installer checks the SHA-256 hashes in [builds.json](builds.json). Other releases and Legends of Kingdom Rush are unsupported.

## Graphical installer

![Example feature selections for each game](docs/installer-en.jpg)

1. Close the games. Run `Kingdom-Rush-Ultrawide-Setup.exe` and let it check your Steam libraries. Switch languages at the top right. If a game is missing or has multiple copies, use **Browse** to choose its Steam library or `steamapps/common` folder.
2. The checkboxes start with the installed features. Set **Ultrawide** and **Controller** independently for each game or use the column headers. Review the changes, click **Apply changes** and confirm.
3. Wait for verification and launch from Steam. Clear both boxes to restore one game or choose **Restore all**, then apply. **Settings** also provides the custom window size option.

Keep the `.krultra.bak` backup next to each game EXE. Use a writable volume supporting hard links, such as NTFS. For a first install, allow free space of twice the size of each selected EXE. Unknown builds are disabled. Save files are untouched. Legacy backups named `Game Name.exe.bak` can be placed in an `Originals` folder beside the installer or selected in Settings. All original files are hash-checked.

The EXE is unsigned. Download from this project's Releases and compare the SHA-256 checksum. The following source instructions are optional.

## Run from source

1. Close the games. Install 64-bit Python for Windows with Python on PATH. Tested with Python 3.13. The installer requires Python 3.11 or newer.
2. [Download the repository ZIP](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/archive/refs/heads/main.zip) and extract it to a separate folder.
3. **Only for Vengeance with controller support**, run the following in the extracted folder. This installs the tools that build the native controller module locally.

~~~powershell
python -m pip install -r requirements-vengeance.txt
~~~

4. Run **setup.cmd**. Pick a game or all detected games. Check status first, then choose ultrawide, controller, both, or restore.

**This modifies the selected game executables.** The installer creates a verified .krultra.bak backup alongside each EXE. Keep the backups. Use a writable NTFS library with enough space for a staging copy and backup. The installer does not change saves, Steam Input settings, or drivers.

## Command line

~~~powershell
python patch.py status
python patch.py install --game classic --ultrawide
python patch.py install --game origins --controller
python patch.py install --game frontiers --game alliance --ultrawide --controller
python patch.py window 1536x648
python patch.py window reset
python patch.py restore --game origins
~~~

Omit --game to select all supported games found. Repeat --game for a subset. If automatic discovery fails or finds more than one copy, append --common "E:\SteamLibrary\steamapps\common" to status, install or restore.

Each install selects a complete profile rebuilt from the original. Installing controller only removes a previously selected ultrawide profile. Restore keeps the backup. If you already have a recognized patched EXE with a missing backup, --originals can point to a directory containing the original files named like "Kingdom Rush.exe.bak".

If a build or output hash is unknown, the installer stops. Check the game version, other mods, and Python environment. Never copy an old backup over an updated game. Steam updates or file verification may remove the mod. All outputs are staged first. Replacement is atomic per game, so if a file is locked, close the games and run status to check which ones changed.

## Display

- Fullscreen uses a desktop-sized borderless window. Wide menus and loading backgrounds may crop decorative artwork. Comics keep the original framing.
- The original trilogy and Alliance support vertical edge panning and wheel zoom on ultrawide battlefields. Scroll down to see the full map. Scroll up to zoom in.
- These four games share the custom window option in %LOCALAPPDATA%\KR-Trilogy-Window.txt. Restart and choose it in windowed mode. Use a size that fits the desktop, at least 640×480, with a ratio between 4:3 and 32:9.
- Vengeance keeps its native camera and window size list.

## Controller

Press R3 to target a nearby tower. Confirm with Cross or A, tilt the left stick toward a radial option, then confirm again. Circle or B cancels. Hold L3 to aim freely. Use D-pad left, up and right for powers. Square or X calls the next wave.

The trilogy and Alliance can snap a power target to the nearest road with R3. When both features are enabled, use the right stick vertically to pan and the triggers to zoom. Vengeance retains native power targeting. On supported screens the prompts follow the last active device. Steam Input may expose a PlayStation controller as an Xbox controller. Static help artwork does not switch.

The added text prompts are in Chinese. The four LÖVE games use the Windows SimHei font for the overlay. Without this font, those hints may be hidden. See [testing and implementation notes](TESTING.md).

This project is unaffiliated with Ironhide Game Studio. No game executables, game artwork, or save files are included. You need your own Steam installation.
