"""The subprocess allowlist must still let a process start on Windows.

It dropped SYSTEMROOT, without which Winsock cannot initialise, so every
Python agent (the fake one included) died importing asyncio with
WinError 10106, and vendor CLIs lost USERPROFILE/APPDATA, where they keep
their sign-in. The allowlist itself (threat T3) must not widen elsewhere.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from orkestra.verify import runner
from orkestra.verify.runner import subprocess_env


class TestWindowsEnvironment:
    def test_windows_keeps_what_a_process_needs_to_start(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(runner, "_ON_WINDOWS", True)
        monkeypatch.setenv("SystemRoot", r"C:\WINDOWS")
        monkeypatch.setenv("USERPROFILE", r"C:\Users\someone")
        monkeypatch.setenv("APPDATA", r"C:\Users\someone\AppData\Roaming")
        monkeypatch.setenv("ORKESTRA_TEST_SECRET_TOKEN", "sk-not-for-children")

        env = {k.upper(): v for k, v in subprocess_env().items()}

        assert env["SYSTEMROOT"] == r"C:\WINDOWS"
        assert env["USERPROFILE"] == r"C:\Users\someone"
        assert env["APPDATA"] == r"C:\Users\someone\AppData\Roaming"
        assert "ORKESTRA_TEST_SECRET_TOKEN" not in env

    def test_other_systems_do_not_gain_windows_variables(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(runner, "_ON_WINDOWS", False)
        monkeypatch.setenv("SYSTEMROOT", r"C:\WINDOWS")

        assert "SYSTEMROOT" not in subprocess_env()

    def test_a_python_child_can_import_asyncio(self) -> None:
        """Observed from a real child: this is what crashed on Windows."""
        child = subprocess.run(
            [sys.executable, "-c", "import asyncio; print('ok')"],
            env=subprocess_env(),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert child.returncode == 0, child.stderr
        assert child.stdout.strip() == "ok"
