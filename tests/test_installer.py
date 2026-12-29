import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch as mock

import installer
import patch


class ManagerTests(unittest.TestCase):
    def test_feature_switches_roundtrip(self):
        for name in patch.MODES:
            self.assertEqual(installer.profile(*installer.flags(name)), name)

    def test_plan_skips_unavailable_and_unchanged_games(self):
        status = {"one": ("ultrawide", "a"), "two": ("both", "b"),
                  "three": ("unknown", "c"), "four": ("duplicate", None)}
        targets = {"one": "controller", "two": "both", "three": "original"}
        self.assertEqual(installer.changes(status, targets), {"one": ("a", "controller")})

    def test_multiple_libraries_and_manual_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp) / x / "steamapps/common" for x in ("steam", "second")]
            for root in roots:
                folder = root / "Kingdom Rush"
                folder.mkdir(parents=True)
                (folder / "Kingdom Rush.exe").write_bytes(b"unknown")
                for candidate in (root, root.parent, root.parent.parent, folder):
                    self.assertEqual(installer.common_folder(candidate), root.resolve())
            with mock.object(patch, "steam_roots", return_value=roots):
                _, result = installer.detect(None, lambda *_: None)
                self.assertEqual(result["classic"], ("duplicate", None))
                self.assertEqual(result["frontiers"], ("missing", None))
                _, result = installer.detect(roots[1], lambda *_: None)
                self.assertEqual(result["classic"][0], "unknown")
                self.assertEqual(result["classic"][1].parent.parent, roots[1])
