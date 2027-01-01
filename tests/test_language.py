"""Run: python -m unittest discover -s tests"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from devvy import lang

JAPANESE = r"[ぁ-んァ-ヶ一-龠]"


class Choice(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, lang, "LANG", "en")
        system = mock.patch.object(lang, "system_language", return_value=None)
        self.system = system.start()
        self.addCleanup(system.stop)

    def choose(self, *argv, **env):
        return lang.choose(list(argv), "DEVVY_LANG", env)

    def test_order(self):
        self.assertEqual(self.choose("--lang", "en", DEVVY_LANG="ja"), "en")
        self.assertEqual(self.choose("--lang=ja", LANG="en_US.UTF-8"), "ja")
        self.assertEqual(self.choose(DEVVY_LANG="auto", LANG="ja_JP.UTF-8"), "ja")
        self.assertEqual(self.choose(LC_ALL="C", LANG="ja_JP.UTF-8"), "en")
        self.assertEqual(self.choose(LANG="fr_FR.UTF-8"), "en")
        self.assertEqual(self.choose(), "en")
        self.system.return_value = "ja"
        self.assertEqual(self.choose(), "ja")
        self.assertEqual(self.choose(LANG="en_US.UTF-8"), "en")


class Command(unittest.TestCase):
    """The menu for real. Every answer here leads to a menu or to "n", so no tool is started."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_cli(self, *args, answers="", **env):
        clean = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("LC_", "LANG", "DEVVY"))
        }
        done = subprocess.run(
            [sys.executable, "-m", "devvy", *args],
            input=answers,
            capture_output=True,
            encoding="utf-8",
            env={**clean, "PYTHONIOENCODING": "utf-8", "LANG": "en_US.UTF-8", **env},
        )
        return done.returncode, done.stdout + done.stderr

    def both(self, *args, answers=""):
        en = self.run_cli(*args, "--lang", "en", answers=answers)
        ja = self.run_cli(*args, "--lang", "ja", answers=answers)
        self.assertEqual(en[0], ja[0])
        self.assertNotRegex(en[1], JAPANESE)
        self.assertRegex(ja[1], JAPANESE)
        return en, ja

    def test_same_answers_in_every_menu(self):
        for name, leave in (
            ("pyproject.toml", 5),
            ("Cargo.toml", 7),
            ("astro.config.mjs", 5),
            ("flake.nix", 6),
        ):
            project = self.dir / name.split(".")[0]
            project.mkdir()
            (project / name).touch()
            # not a number, out of range, then the last entry: it has to end here
            en, ja = self.both(str(project), answers=f"x\n99\n{leave}\n")
            self.assertEqual(en[0], 0)
            self.assertIn(f"{leave}. exit", en[1])
            self.assertIn(f"{leave}. 終了", ja[1])
            self.assertIn("'x' は数字ではありません。", ja[1])

    def test_init_asks_first(self):
        (self.dir / "pyproject.toml").touch()
        for answer in ("n", "", "はい"):
            en, ja = self.both(str(self.dir), answers=f"4\n{answer}\n5\n")
            self.assertIn("Are you sure you want to run this command?(y/N)", en[1])
            self.assertIn("このコマンドを実行しますか？(y/N)", ja[1])
            self.assertNotIn("Enter キーで続けます", ja[1])

    def test_help_and_errors(self):
        self.assertEqual(self.both("--help")[1][0], 0)
        self.assertEqual(self.both(str(self.dir))[1][0], 0)
        self.assertEqual(self.both(str(self.dir / "missing"))[1][0], 2)
        self.assertEqual(self.both("--nope")[1][0], 2)
        self.assertEqual(self.run_cli("--lang", "fr")[0], 2)

    def test_environment(self):
        self.assertRegex(self.run_cli("--help", LANG="ja_JP.UTF-8")[1], JAPANESE)
        self.assertRegex(self.run_cli("--help", DEVVY_LANG="ja")[1], JAPANESE)
        self.assertNotRegex(
            self.run_cli("--help", DEVVY_LANG="en", LANG="ja_JP.UTF-8")[1], JAPANESE
        )


if __name__ == "__main__":
    unittest.main()
