"""Run the published `completion-evidence` hook with `pre-commit try-repo` in a fixture."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

PLAN = 'docs/knowledge/data/plans/20260101-fixture.md'
PLAN_TEXT = '# Fixture\n\n## Implementation Steps\n\n- [ ] First task.\n'
# A hook exports these variables. If a fixture receives one of them from its parent process,
# Git in the fixture uses the outer repository.
GIT_VARIABLES = ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE')
IDENTITY = (
    '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
    '-c', 'commit.gpgsign=false',
)  # fmt: skip


def run(root: Path, *command: str) -> subprocess.CompletedProcess[str]:
    """Run a command in the consuming repository, with temporary files under the scratch."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_VARIABLES}
    return subprocess.run(
        command,
        cwd=root,
        # `try-repo` keeps its clone and its pre-commit cache in a temporary directory.
        env={**env, 'TMPDIR': str(root.parent)},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def consumer(plugin_tmp_path: Path) -> Path:
    """Return a consuming repository with a ticked plan task staged."""
    root = plugin_tmp_path / 'consumer'
    (root / PLAN).parent.mkdir(parents=True)
    (root / PLAN).write_text(PLAN_TEXT)
    assert run(root, 'git', 'init', '--quiet', '--initial-branch=main').returncode == 0
    run(root, 'git', 'add', '--all')
    committed = run(root, 'git', *IDENTITY, 'commit', '--quiet', '-m', 'Add the plan')
    assert committed.returncode == 0, committed.stderr
    (root / PLAN).write_text(PLAN_TEXT.replace('- [ ]', '- [x]'))
    run(root, 'git', 'add', PLAN)
    return root


def try_published_hook(
    consumer: Path, plugin_root: Path, message: str
) -> subprocess.CompletedProcess[str]:
    """Run the hook that this repository publishes on a commit message in the consumer."""
    message_file = consumer.parent / 'COMMIT_EDITMSG'
    message_file.write_text(message)
    return run(
        consumer, sys.executable, '-m', 'pre_commit', 'try-repo',
        str(plugin_root.parents[2]), 'completion-evidence',
        '--hook-stage', 'commit-msg', '--commit-msg-filename', str(message_file),
    )  # fmt: skip


def test_published_hook_refuses_a_tick_without_evidence(consumer: Path, plugin_root: Path) -> None:
    """A message with no block for a ticked plan task fails, and the output names the task."""
    result = try_published_hook(consumer, plugin_root, 'Do the first task\n')

    assert result.returncode != 0
    assert f'{PLAN}: First task.' in result.stdout + result.stderr


def test_published_hook_accepts_a_tick_with_evidence(consumer: Path, plugin_root: Path) -> None:
    """A message with a block for the one ticked plan task passes."""
    result = try_published_hook(
        consumer, plugin_root,
        'Do the first task\n\n---\ncompletion evidence:\n`pytest` passed.\n',
    )  # fmt: skip

    assert result.returncode == 0, result.stdout + result.stderr
    assert 'completion-evidence' in result.stdout
    assert 'Passed' in result.stdout
