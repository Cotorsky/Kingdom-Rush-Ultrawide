# Testing and implementation

## Run without the games

Run from the repository root with Python 3.11 or newer.

~~~powershell
python -m unittest discover -s tests -v
~~~

The suite exercises a synthetic fused ZIP, independent feature selection, Steam library parsing, window settings, backup validation, refusal of unexpected input/output hashes, and repeated profile changes. The assembly equivalence test runs if keystone-engine is installed. All fixtures live in temporary directories.

## Build the standalone installer

Use a clean Windows x64 CPython 3.13 environment with Tcl/Tk. The release build used 3.13.15. From the repository root, run these commands in PowerShell.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe build_installer.py
Get-FileHash .\dist\Kingdom-Rush-Ultrawide-Setup.exe -Algorithm SHA256
~~~

The build uses only project sources and build tools. It generates the Vengeance controller edits from source in a temporary directory, embeds those edits and the Lua files, and excludes Zig, Keystone and pefile from the runtime. PyInstaller bundles Python and Tcl/Tk. It writes an EXE and checksum file under `dist`. No game files or backups are build inputs. Publish only these two artifacts.

To test the EXE independently, copy it to an empty directory. Use `Kingdom-Rush-Ultrawide-Setup.exe --common "X:\Test Library\steamapps\common"` to limit the initial scan to a folder containing test copies. **Auto-detect** resets this override. Check both languages, switch profiles as described below, and verify the resulting hashes and backups against builds.json. Test automatic discovery separately without applying changes.

## Local integration checks

The initial Windows build was checked on copies of all five matching Steam executables, using Python 3.13, the bundled zlib, and the pinned optional dependencies. Each copy followed this sequence.

1. Install ultrawide only and compare the result with the previously tested display build.
2. Switch to controller only. Check that the four LÖVE games retain the stock resolution filter and that the wrapper does not set a window mode.
3. Switch to both. Compare the output with the previously tested combined build.
4. Restore and compare every EXE against the original SHA-256.

These 20 file checks do not establish that every screen works. Previous play tests used isolated game directories, virtual controllers and scripted inputs. The independently packaged controller-only profile has less gameplay coverage than the combined build. Not every stage, controller, DPI, display topology, or language has been tested.

For a play test, try a menu selection, save slot selection, flag selection, tower build and upgrade, pause/resume and a targeted power. On ultrawide screens, check that clicking a tower after panning selects the visible tower and that menu buttons stay on screen. With two controller types, switch devices between selections and verify that prompts change without a second activation.

## Source layout

- patch.py discovers Steam libraries, validates inputs, builds local copies, and switches profiles. The profile hashes deliberately limit support to the tested builds.
- love_patch.py renames the original entry inside a staged archive and installs the Lua wrapper. Only the display profile changes the resolution filter in the launcher. The old entry, game data and every other original member stay local.
- lua/display.lua supplies desktop fullscreen and the custom size list. camera.lua, menus.lua and loading.lua handle the trilogy. alliance.lua adapts the sequel's existing camera. controller.lua handles selectable controls, prompts and focus. stock.lua is the small entry point used for controllers without display changes.
- vengeance.py contains the Vengeance display adjustments and their assembly source. The small preassembled layout routines are checked against that source in the tests.
- vengeance_controller.py builds the game-specific controller module from native/ in a temporary folder. The source targets the exact Windows Steam release in builds.json. The native UI reads the game's scene hierarchy to locate selectable buttons, flags and towers. labels.h contains short rasterized text labels for our new overlay. No game textures are embedded.

If a later game, compiler or compression-library version changes the output, investigate and test the new build before updating hashes. Keep game files, local backups, saves and compiled executables out of commits.
