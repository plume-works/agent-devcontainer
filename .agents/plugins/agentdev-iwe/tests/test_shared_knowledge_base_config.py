#!/usr/bin/env python3

"""Behavior tests for the .agentdev.toml table that shared-knowledge-base reads."""

from __future__ import annotations

from pathlib import Path

from iwe_git_fixtures import outcome
import pytest
from shared_knowledge_base_fixtures import World

OTHER_TABLE = '[pr-review.review-app]\nop-vault-id = "Agents"\n'


@pytest.mark.parametrize('config', [None, OTHER_TABLE], ids=['no-file', 'no-table'])
def test_unconfigured_checkout_is_reported(
    plugin_root: Path, plugin_tmp_path: Path, config: str | None
) -> None:
    """A checkout that did not opt in ends before any clone."""
    world = World(plugin_root, plugin_tmp_path)
    world.configure(config)

    completed = world.run('list')

    assert outcome(completed) == (3, 'RESULT=NOT_CONFIGURED')
    assert 'COMMIT=' not in completed.stdout


@pytest.mark.parametrize(
    'config',
    [
        '[shared-knowledge-base\n',
        '[shared-knowledge-base]\nrepo = "\udce9/shared"\n',
        'shared-knowledge-base = "example/shared"\n',
        '[shared-knowledge-base]\n',
        '[shared-knowledge-base]\nrepo = 7\n',
        '[shared-knowledge-base]\nrepo = "https://github.com/example/shared"\n',
    ],
    ids=[
        'not-toml',
        'not-utf-8',
        'not-a-table',
        'no-repo',
        'repo-not-a-string',
        'repo-not-owner-name',
    ],
)
def test_invalid_table_is_a_preflight_error(
    plugin_root: Path, plugin_tmp_path: Path, config: str
) -> None:
    """A setting that names no repository stops the run and names the file."""
    world = World(plugin_root, plugin_tmp_path)
    world.configure(config)

    completed = world.run('list')

    assert outcome(completed) == (2, 'RESULT=PREFLIGHT_ERROR')
    assert '.agentdev.toml' in completed.stderr
    assert 'COMMIT=' not in completed.stdout
