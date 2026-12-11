"""Run the published `completion-evidence` hook from a consuming fixture repository."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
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


def run(root: Path, home: Path, *command: str) -> subprocess.CompletedProcess[str]:
    """Run a command in a fixture repository, with the pre-commit cache under the scratch."""
    env = {k: v for k, v in os.environ.items() if k not in GIT_VARIABLES}
    return subprocess.run(
        command,
        cwd=root,
        env={**env, 'PRE_COMMIT_HOME': str(home)},
        capture_output=True,
        text=True,
        check=False,
    )


def git(root: Path, home: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """Run Git in a fixture repository with a fixed identity."""
    return run(root, home, 'git', *IDENTITY, *arguments)


@pytest.fixture
def consumer(plugin_root: Path, plugin_tmp_path: Path) -> tuple[Path, Path]:
    """
    Return a consuming repository with a ticked plan task staged, and its pre-commit cache.

    Its `commit-msg` hook is the hook that a scratch publisher repository publishes.
    """
    home = plugin_tmp_path / 'pre-commit-home'
    publisher = plugin_tmp_path / 'publisher'
    plugin = publisher / plugin_root.relative_to(plugin_root.parents[2])
    shutil.copytree(
        plugin_root / 'bin', plugin / 'bin', ignore=shutil.ignore_patterns('__pycache__')
    )
    shutil.copy(plugin_root / 'pyproject.toml', plugin)
    shutil.copy(plugin_root.parents[2] / '.pre-commit-hooks.yaml', publisher)
    assert git(publisher, home, 'init', '--quiet', '--initial-branch=main').returncode == 0
    git(publisher, home, 'add', '--all')
    assert git(publisher, home, 'commit', '--quiet', '-m', 'Publish').returncode == 0
    revision = git(publisher, home, 'rev-parse', 'HEAD').stdout.strip()

    root = plugin_tmp_path / 'consumer'
    (root / PLAN).parent.mkdir(parents=True)
    (root / PLAN).write_text(PLAN_TEXT)
    (root / '.pre-commit-config.yaml').write_text(
        'default_install_hook_types: [commit-msg]\n'
        'repos:\n'
        f'  - repo: {publisher}\n'
        f'    rev: {revision}\n'
        '    hooks:\n'
        '      - id: completion-evidence\n'
    )
    assert git(root, home, 'init', '--quiet', '--initial-branch=main').returncode == 0
    git(root, home, 'add', '--all')
    assert git(root, home, 'commit', '--quiet', '-m', 'Add the plan').returncode == 0
    installed = run(root, home, sys.executable, '-m', 'pre_commit', 'install')
    assert installed.returncode == 0, installed.stderr
    (root / PLAN).write_text(PLAN_TEXT.replace('- [ ]', '- [x]'))
    git(root, home, 'add', PLAN)
    return root, home


def test_published_hook_refuses_a_tick_without_evidence(consumer: tuple[Path, Path]) -> None:
    """A commit that ticks a plan task with no block fails, and the output names the task."""
    root, home = consumer

    result = git(root, home, 'commit', '--quiet', '-m', 'Do the first task')

    assert result.returncode != 0
    assert f'{PLAN}: First task.' in result.stdout + result.stderr


def test_published_hook_accepts_a_tick_with_evidence(consumer: tuple[Path, Path]) -> None:
    """A commit that ticks one plan task with a block succeeds."""
    root, home = consumer

    result = git(
        root, home, 'commit', '--quiet', '-m',
        'Do the first task\n\n---\ncompletion evidence:\n`pytest` passed.\n',
    )  # fmt: skip

    assert result.returncode == 0, result.stdout + result.stderr
    assert git(root, home, 'log', '--format=%s', '-1').stdout.strip() == 'Do the first task'
