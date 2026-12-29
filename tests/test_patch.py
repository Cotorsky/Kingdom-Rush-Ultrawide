"""No Steam account, game files or devices needed."""
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch as replace

import love_patch
import patch
import vengeance


class ProfileTests(unittest.TestCase):
    def test_profiles_do_not_share_behavior(self):
        for key in ("classic", "frontiers", "origins", "alliance"):
            for wide, pad in ((True, False), (False, True), (True, True)):
                with self.subTest(game=key, wide=wide, controller=pad):
                    s = love_patch.wrapper(key, wide, pad)
                    self.assertEqual(s.count(b'load("kr00.lua")'), 1)
                    self.assertEqual(b"getFullscreenModes" in s, wide)
                    self.assertEqual(b"MAX_SCREEN_ASPECT" in s, wide)
                    self.assertEqual(b"getJoysticks" in s, pad)
                    self.assertEqual(b"local function road(" in s, pad)
                    self.assertEqual(b"function mapCamera" in s, wide and key != "alliance")
                    self.assertEqual(b"function world()" in s, wide and key == "alliance")
                    self.assertNotIn(b"@alliance-only", s)
                    self.assertNotIn(b"[DEBUG", s)
                    self.assertNotIn(b"screen_comics", s)

    def test_library_parser(self):
        vdf = r'''
          "0" {
            "path"    "D:\\Test Library\\Steam"
            "apps" { "246420" "1" }
          }
        '''
        self.assertEqual(list(patch.library_paths(vdf)), [Path(r"D:\Test Library\Steam")])

    def test_window_size(self):
        with tempfile.TemporaryDirectory() as tmp, replace.dict(os.environ, LOCALAPPDATA=tmp):
            f = Path(tmp) / "KR-Trilogy-Window.txt"
            patch.window_size("1536x648")
            self.assertEqual(f.read_text(), "1536x648")
            for value in ("1x2", "900x900", "5120x500", "x"):
                with self.assertRaises(ValueError):
                    patch.window_size(value)
            patch.window_size("reset")
            self.assertFalse(f.exists())

    def test_fused_archive_preserves_every_other_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            for wide in (True, False):
                f = Path(tmp) / "fixture.bin"
                f.write_bytes(b"test prefix")
                with zipfile.ZipFile(f, "a") as z:
                    z.writestr("main.lua", b"original entry")
                    z.writestr(love_patch.SETTINGS, love_patch.OLD)
                    z.writestr("other", b"untouched")
                love_patch.patch(f, "classic", wide, True)
                self.assertTrue(f.read_bytes().startswith(b"test prefix"))
                with zipfile.ZipFile(f) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.read("kr00.lua"), b"original entry")
                    self.assertEqual(z.read("other"), b"untouched")
                    self.assertEqual(z.read(love_patch.SETTINGS), love_patch.NEW if wide else love_patch.OLD)
                    self.assertEqual(z.read("main.lua"), love_patch.wrapper("classic", wide, True))
                    self.assertEqual(len(z.namelist()), len(set(z.namelist())))

    def test_assembly_matches_embedded_layout(self):
        try:
            from keystone import Ks, KS_ARCH_X86, KS_MODE_64
        except ImportError:
            self.skipTest("Requires optional keystone-engine")
        ks = Ks(KS_ARCH_X86, KS_MODE_64)
        rva = vengeance.LAYOUT_RVA
        for (_, source), expected in zip(vengeance.ROUTINES, vengeance.ENCODED, strict=True):
            self.assertEqual(bytes(ks.asm(source, rva)[0]), expected)
            rva += len(expected)


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.files = {}
        spec = {}
        for key in ("classic", "origins"):
            folder = self.folder / key
            folder.mkdir()
            exe = folder / (key + ".exe")
            self.files[key] = exe
            spec[key] = {"name": key}
            for mode in reversed(patch.MODES):
                exe.write_bytes(mode.encode())
                spec[key][mode] = patch.sha(exe)
        self.enterContext(replace.object(patch, "BUILDS", spec))
        self.enterContext(replace.object(patch, "build_copy",
                                       lambda f, key, mode: f.write_bytes(mode.encode())))

    def test_install_different_profiles_together(self):
        events = []
        profiles = {"classic": (self.files["classic"], "ultrawide"),
                    "origins": (self.files["origins"], "controller")}
        patch.install_profiles(profiles, progress=lambda *args: events.append(args))
        self.assertEqual([event[0] for event in events], ["prepare"] * 2 + ["apply"] * 2)
        for path, mode in profiles.values():
            self.assertEqual(path.read_text(), mode)
            self.assertEqual(patch.backup_for(path).read_text(), "original")

    def test_round_trip(self):
        self.assertEqual(patch.locate(None, self.folder), self.files)
        for mode in ("controller", "both", "both", "ultrawide", "original"):
            patch.install(self.files, mode)
            for exe in self.files.values():
                self.assertEqual(exe.read_text(), mode)
                self.assertEqual(patch.backup_for(exe).read_text(), "original")

    def test_unknown_second_game_leaves_first_intact(self):
        self.files["origins"].write_bytes(b"updated")
        with self.assertRaises(ValueError):
            patch.install(self.files, "both")
        self.assertEqual(self.files["classic"].read_text(), "original")
        self.assertFalse(any(self.folder.rglob(".krultra-*")))

    def test_invalid_backup(self):
        patch.backup_for(self.files["classic"]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            patch.install(self.files, "controller")
        self.assertEqual(self.files["classic"].read_text(), "original")

    def test_invalid_output(self):
        with replace.object(patch, "build_copy", lambda *args: None):
            with self.assertRaises(ValueError):
                patch.install(self.files, "both")
        self.assertFalse(any(self.folder.rglob("*.bak")))
        self.assertEqual(self.files["classic"].read_text(), "original")


if __name__ == "__main__":
    unittest.main()
