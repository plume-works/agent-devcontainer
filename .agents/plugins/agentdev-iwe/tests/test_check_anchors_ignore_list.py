"""Run the `check-anchors` script with an ignore list in synthetic repository trees."""

from __future__ import annotations

import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = str(Path(__file__).resolve().parents[1] / 'bin' / 'check-anchors')
_LOADER = importlib.machinery.SourceFileLoader('check_anchors', SCRIPT)
_SPEC = importlib.util.spec_from_file_location('check_anchors', SCRIPT, loader=_LOADER)
assert _SPEC and _SPEC.loader
_MODULE = importlib.util.module_from_spec(_SPEC)
# `dataclass` looks its class's module up in `sys.modules`.
sys.modules['check_anchors'] = _MODULE
_SPEC.loader.exec_module(_MODULE)
IGNORE_LIST = _MODULE.IGNORE_LIST

RECORD = 'docs/knowledge/data/as-built/hypervisor.md'
GUIDE = 'docs/knowledge/data/guides/backup.md'


@pytest.fixture
def tree(plugin_tmp_path: Path) -> Path:
    """Return a repository root holding an as-built record and a guide that name `root@pam`."""
    for relative in (RECORD, GUIDE):
        path = plugin_tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\ntype: x\n---\n\nLog in as `root@pam`.\n')
    return plugin_tmp_path


def check(tree: Path, ignore_list: str) -> subprocess.CompletedProcess[str]:
    """Write the ignore list into the tree and run the checker from the tree's root."""
    (tree / IGNORE_LIST).write_text(ignore_list)
    return subprocess.run(
        [SCRIPT], cwd=tree, capture_output=True, text=True, check=False
    )  # fmt: skip


def test_a_listed_span_is_skipped_only_in_its_file(tree: Path) -> None:
    """The span listed for the record passes there and still fails in the guide."""
    result = check(tree, f'{RECORD}:\n  - root@pam\n')

    assert result.stdout.splitlines() == [
        f'{GUIDE}:5 [anchor] `root@pam` does not resolve: file not found'
    ]


def test_spans_listed_for_every_file_pass(tree: Path) -> None:
    """With the span listed for both files, the check passes."""
    result = check(tree, f'{RECORD}:\n  - root@pam\n{GUIDE}:\n  - root@pam\n')

    assert result.returncode == 0, result.stdout


def test_an_entry_that_skips_nothing_is_reported(tree: Path) -> None:
    """A listed span that is not an unresolved anchor in its file is a stale entry."""
    (tree / GUIDE).write_text('# Backup\n')

    result = check(tree, f'{RECORD}:\n  - root@pam\n  - user@192.0.2.10\n{GUIDE}:\n  - root@pam\n')

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        f'{IGNORE_LIST}:3 [ignore-list] `user@192.0.2.10` is not an unresolved anchor in '
        f'{RECORD}; remove the entry',
        f'{IGNORE_LIST}:5 [ignore-list] `root@pam` is not an unresolved anchor in '
        f'{GUIDE}; remove the entry',
    ]


def test_an_entry_for_an_anchor_that_resolves_is_reported(tree: Path) -> None:
    """Once the span resolves, its entry skips nothing and is reported."""
    (tree / 'root').write_text('pam\n')

    result = check(tree, f'{RECORD}:\n  - root@pam\n')

    assert result.returncode == 1
    assert f'{IGNORE_LIST}:2 [ignore-list] `root@pam`' in result.stdout


def test_a_line_number_reference_is_never_ignored(tree: Path) -> None:
    """Listing a line-number reference skips nothing: it is reported, and so is the entry."""
    (tree / RECORD).write_text('---\ntype: x\n---\n\nSee `tool.py:7`.\n')
    (tree / GUIDE).write_text('# Backup\n')

    result = check(tree, f'{RECORD}:\n  - tool.py:7\n')

    assert result.returncode == 1
    assert f'{RECORD}:5 [line-number]' in result.stdout
    assert f'{IGNORE_LIST}:2 [ignore-list] `tool.py:7`' in result.stdout


@pytest.mark.parametrize(
    'ignore_list',
    ['- root@pam\n', f'{RECORD}: root@pam\n', f'{RECORD}:\n  - [root@pam]\n', f'{RECORD}: [\n'],
)
def test_a_malformed_ignore_list_is_reported(tree: Path, ignore_list: str) -> None:
    """A list that is not a file path mapped to a list of spans fails, with no traceback."""
    result = check(tree, ignore_list)

    assert result.returncode == 1
    assert f'{IGNORE_LIST}:' in result.stdout
    assert '[ignore-list]' in result.stdout
    assert 'Traceback' not in result.stderr, result.stderr


def test_an_empty_ignore_list_changes_nothing(tree: Path) -> None:
    """An empty list skips nothing and reports nothing of its own."""
    result = check(tree, '')

    assert result.returncode == 1
    assert '[ignore-list]' not in result.stdout
    assert result.stdout.count('[anchor]') == 2
