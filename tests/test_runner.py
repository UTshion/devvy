"""Run: python -m unittest discover -s tests"""

import io
import os
import sys
import unittest
from unittest import mock

from rich.console import Console
from rich.theme import Theme

from devvy import runner

THEME = Theme({"warning": "red", "success": "green"})
CARGO = (
    "import sys\n"
    "sys.stderr.write('\\x1b[1m    Building\\x1b[0m [=>   ] 1/4: syn\\r\\x1b[K')\n"
    "print('   Compiling [x] v1', file=sys.stderr)\n"
    "sys.exit(int(sys.argv[1]))"
)


def on_terminal(commands, **env):
    out = io.StringIO()
    with mock.patch.dict(os.environ, {"TERM": "xterm", **env}):
        for name in ("CI", "NO_COLOR"):
            if name not in env:
                os.environ.pop(name, None)
        console = Console(file=out, force_terminal=True, width=100, theme=THEME)
        runner.run(console, commands, "compiling", "cargo build")
    return out.getvalue()


class Run(unittest.TestCase):
    def test_output_above_and_cursor_back(self):
        text = on_terminal([[sys.executable, "-c", CARGO, "0"]])
        self.assertIn("Compiling [x] v1", text)  # not taken for markup
        self.assertNotIn("Building", text)
        self.assertIn("✔", text)
        self.assertGreater(text.rfind("\x1b[?25h"), text.rfind("\x1b[?25l"))

    def test_failure(self):
        text = on_terminal([[sys.executable, "-c", CARGO, "101"]])
        self.assertIn("✘", text)
        self.assertIn("exit code 101", text)

    def test_every_command_runs(self):
        fail = [sys.executable, "-c", "print('r' + 'an'); raise SystemExit(2)"]
        self.assertEqual(on_terminal([fail, fail, fail]).count("ran"), 3)

    def test_ci_keeps_the_plain_call(self):
        with mock.patch.object(runner.subprocess, "run") as plain:
            self.assertEqual(on_terminal([["cargo", "build"]], CI="true"), "")
        plain.assert_called_once_with(["cargo", "build"])

    def test_cargo_progress(self):
        found = runner.CARGO_PROGRESS.match("    Building [====>    ] 12/45: syn, serde(build)")
        self.assertEqual(found.groups(), ("12", "45", "syn, serde(build)"))


if __name__ == "__main__":
    unittest.main()
