"""The demo's gate must reach the kernel naming the interpreter it was given.

`orkestra demo` pasted `sys.executable` into its config raw, and that string
is parsed twice on the way to exec. TOML read the backslashes of a Windows
path as escapes, so the config did not load; shlex split on spaces, so on any
system a virtualenv under "My Projects" produced a gate for a program that
does not exist. Either way the first thing a newcomer runs failed.
"""

from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from orkestra.cli.demo import _demo_config
from orkestra.cli.main import app
from orkestra.schemas.config import load_config
from tests.cli.asserts import assert_exit

runner = CliRunner()


@pytest.mark.parametrize(
    "python",
    [
        r"C:\Users\someone\project\.venv\Scripts\python.exe",
        r"C:\Program Files\Python312\python.exe",
        "/Users/someone/My Projects/.venv/bin/python",
        "/home/o'brien/.venv/bin/python",
    ],
)
def test_gate_survives_toml_and_shlex(tmp_path: Path, python: str) -> None:
    config = tmp_path / "config.toml"
    config.write_text(_demo_config(python), encoding="utf-8")

    [command] = load_config(config).verify.commands
    executable, *arguments = shlex.split(command)

    assert Path(executable) == Path(python)
    assert arguments == ["check_demo.py"]


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
def test_demo_completes_from_a_path_with_a_space(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The whole demo, run by an interpreter that lives under "My Projects"."""
    python = tmp_path / "My Projects" / "python"
    python.parent.mkdir()
    python.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
    python.chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(python))
    monkeypatch.chdir(tmp_path)

    result = runner.invoke(app, ["demo", "--path", str(tmp_path / "d")])

    assert_exit(result, 0)
