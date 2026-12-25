import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import setup

BASH = Path("C:/Git/bin/bash.exe")


class SetOpencodeShell(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "opencode.jsonc"
        for name, value in (("IS_WIN", True), ("OPENCODE_DIR", Path(folder.name)),
                            ("find_git_bash", lambda: BASH), ("_need_action", mock.Mock()),
                            ("bold", mock.Mock()), ("ok", mock.Mock()), ("warn", mock.Mock())):
            patcher = mock.patch.object(setup, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_setup(self, **kwargs):
        return setup.set_opencode_shell({"opencode": True}, **kwargs)

    def test_writes_git_bash_when_the_file_is_missing(self):
        self.assertTrue(self.run_setup())
        self.assertEqual(json.loads(self.path.read_text())["shell"], BASH.as_posix())

    def test_keeps_other_keys(self):
        self.path.write_text('{"theme": "x"}')
        self.run_setup()
        self.assertEqual(json.loads(self.path.read_text())["theme"], "x")

    def test_does_not_overwrite_another_shell_or_an_unreadable_file(self):
        for text in ('{"shell": "pwsh"}', "// comment\n{}"):
            self.path.write_text(text)
            self.assertFalse(self.run_setup())
            self.assertEqual(self.path.read_text(), text)

    def test_verify_writes_nothing(self):
        self.assertFalse(self.run_setup(write=False))
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
