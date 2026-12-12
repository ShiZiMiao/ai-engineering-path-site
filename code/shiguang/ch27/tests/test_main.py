from __future__ import annotations

from argparse import Namespace

from main import cmd_check


def test_cmd_check() -> None:
    cmd_check(Namespace(seed=42))
