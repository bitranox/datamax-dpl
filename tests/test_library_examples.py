"""docs/library.md names the whole public API, and every Python example on it runs."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import datamax_dpl

_PAGE = Path(__file__).resolve().parents[1] / "docs" / "library.md"
_BLOCK = re.compile(r"^```python\n(.*?)^```$", re.MULTILINE | re.DOTALL)
#: How a str Enum prints when the example forgets ``.value``: the class name, not the code a reader looks up.
_ENUM_REPR = re.compile(r"\b(?:FindingCode|Severity)\.[A-Z_]+")


def _examples() -> list[str]:
    return _BLOCK.findall(_PAGE.read_text(encoding="utf-8"))


def _in_a_code_span(name: str) -> re.Pattern[str]:
    """The name as a whole word inside backticks, a call such as ``name(...)`` included."""
    return re.compile(rf"`[^`\n]*\b{re.escape(name)}\b[^`\n]*`")


@pytest.mark.os_agnostic
def test_the_page_still_holds_its_first_example() -> None:
    """A changed fence must not leave the test below with nothing to run."""
    assert "# b'" in _examples()[0]


@pytest.mark.os_agnostic
@pytest.mark.parametrize("name", sorted(datamax_dpl.__all__))
def test_the_page_names_every_public_name(name: str) -> None:
    prose = _BLOCK.sub("", _PAGE.read_text(encoding="utf-8"))
    assert _in_a_code_span(name).search(prose), f"docs/library.md does not name {name}"


@pytest.mark.os_agnostic
@pytest.mark.parametrize("example", _examples(), ids=range(len(_examples())))
def test_an_example_runs_and_prints_plain_values(example: str, tmp_path: Path) -> None:
    script = tmp_path / "example.py"
    script.write_text(example, encoding="utf-8")
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    finished = subprocess.run(  # noqa: S603 - this interpreter running the page's own example
        [sys.executable, str(script)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
        cwd=tmp_path,
        env=environment,
    )
    assert finished.returncode == 0, finished.stderr
    assert finished.stdout.strip()
    assert _ENUM_REPR.findall(finished.stdout) == []
    # A comment showing printed bytes is what the example prints.
    shown = [line.removeprefix("# ") for line in example.splitlines() if line.startswith("# b'")]
    assert [line for line in shown if line not in finished.stdout.splitlines()] == []
