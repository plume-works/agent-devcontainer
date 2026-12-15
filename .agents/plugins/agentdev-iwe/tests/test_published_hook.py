"""Run the published hooks with `pre-commit try-repo` in fixture repositories."""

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


BUG = '---\ntype: bug\nstage: done\n---\n\n# Bug: example\n\n## Symptom\n\nIt breaks.\n'
HUB_CONFIG = '[workspace]\npath = "docs/knowledge"\n\n[schemas.hub]\nmatch = ["data/plans"]\n'
HUB = '---\ntype: hub\n---\n\n# Plans\n\n'
GRAPH_HOOKS = {
    'ship-records': (
        {'docs/knowledge/data/archive/1.0.0/bugs/example.md': BUG},
        {'docs/knowledge/data/archive/1.0.0/bugs/example.md': f'{BUG}\n## Fix\n\nFixed.\n'},
        'docs/knowledge/data/archive/1.0.0/bugs/example.md:1 ',
    ),
    'hub-order': (
        {
            '.iwe/config.toml': HUB_CONFIG,
            'docs/knowledge/data/plans.md': f'{HUB}[B](plans/b.md)\n\n[A](plans/a.md)\n',
        },
        {
            '.iwe/config.toml': HUB_CONFIG,
            'docs/knowledge/data/plans.md': f'{HUB}[A](plans/a.md)\n\n[B](plans/b.md)\n',
        },
        'data/plans: plans/a.md is out of order',
    ),
    'banned-frontmatter-keys': (
        {'docs/knowledge/data/note.md': '---\ntype: note\nstatus: x\n---\n# Note\n'},
        {'docs/knowledge/data/note.md': '---\ntype: note\n---\n# Note\n'},
        'docs/knowledge/data/note.md: status',
    ),
    'check-anchors': (
        {'docs/knowledge/data/bugs/example.md': f'{BUG}\nSee `tool.py:7`.\n'},
        {'docs/knowledge/data/bugs/example.md': f'{BUG}\nSee `tool.py@main`.\n', 'tool.py': ''},
        'docs/knowledge/data/bugs/example.md:',
    ),
}


def try_graph_hook(
    plugin_tmp_path: Path, plugin_root: Path, hook: str, files: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run a published graph hook over every file of a consuming repository holding `files`."""
    root = plugin_tmp_path / 'consumer'
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    assert run(root, 'git', 'init', '--quiet', '--initial-branch=main').returncode == 0
    run(root, 'git', 'add', '--all')
    return run(
        root, sys.executable, '-m', 'pre_commit', 'try-repo',
        str(plugin_root.parents[2]), hook, '--all-files',
    )  # fmt: skip


@pytest.mark.parametrize('hook', GRAPH_HOOKS)
def test_published_graph_hook_refuses_a_broken_graph(
    plugin_tmp_path: Path, plugin_root: Path, hook: str
) -> None:
    """A graph that breaks the hook's rule fails, and the output names the problem."""
    broken, _, problem = GRAPH_HOOKS[hook]

    result = try_graph_hook(plugin_tmp_path, plugin_root, hook, broken)

    assert result.returncode != 0
    assert problem in result.stdout


@pytest.mark.parametrize('hook', GRAPH_HOOKS)
def test_published_graph_hook_accepts_a_sound_graph(
    plugin_tmp_path: Path, plugin_root: Path, hook: str
) -> None:
    """A graph that keeps the hook's rule passes."""
    _, sound, _ = GRAPH_HOOKS[hook]

    result = try_graph_hook(plugin_tmp_path, plugin_root, hook, sound)

    assert result.returncode == 0, result.stdout + result.stderr
    assert 'Passed' in result.stdout


def test_published_shared_ranks_hook_names_a_shared_rank_and_passes(
    plugin_tmp_path: Path, plugin_root: Path
) -> None:
    """Two work items at one rank are named, and the hook still passes."""
    task = '---\ntype: task\nstage: pending\nrank: 100\n---\n# Task\n'
    files = {f'docs/knowledge/data/backlog/{name}.md': task for name in ('alpha', 'beta')}

    result = try_graph_hook(plugin_tmp_path, plugin_root, 'shared-ranks', files)

    assert result.returncode == 0, result.stdout + result.stderr
    assert 'rank 100 is shared by data/backlog/alpha, data/backlog/beta' in result.stdout


def test_published_check_anchors_hook_skips_a_listed_span_only_in_its_file(
    plugin_tmp_path: Path, plugin_root: Path
) -> None:
    """The consumer's ignore list lets one file name `root@pam`; another file still fails."""
    record = '---\ntype: as-built\n---\n\n# Hypervisor\n\nLog in as `root@pam`.\n'
    files = {
        'docs/knowledge/check-anchors-ignore.yml': (
            'docs/knowledge/data/as-built/hypervisor.md:\n  - root@pam\n'
        ),
        'docs/knowledge/data/as-built/hypervisor.md': record,
        'docs/knowledge/data/guides/backup.md': record,
    }

    result = try_graph_hook(plugin_tmp_path, plugin_root, 'check-anchors', files)

    assert result.returncode != 0
    assert 'docs/knowledge/data/guides/backup.md:7 [anchor] `root@pam`' in result.stdout
    assert 'hypervisor.md' not in result.stdout


def test_published_check_anchors_hook_leaves_line_numbers_in_the_archive(
    plugin_tmp_path: Path, plugin_root: Path
) -> None:
    """Line numbers pass in an archived plan and still fail in a live guide."""
    files = {
        'docs/knowledge/data/archive/1.0.0/plans/20260101-old.md': '# Old\n\nSee `gone.py:7`.\n',
        'docs/knowledge/data/guides/setup.md': '# Setup\n\nSee `gone.py:7`.\n',
    }

    result = try_graph_hook(plugin_tmp_path, plugin_root, 'check-anchors', files)

    assert result.returncode != 0
    assert 'docs/knowledge/data/guides/setup.md:3 [line-number]' in result.stdout
    assert 'archive' not in result.stdout
