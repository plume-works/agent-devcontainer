#!/usr/bin/env python3

"""Behavior tests for shared-knowledge-base show."""

from __future__ import annotations

from pathlib import Path

from iwe_git_fixtures import outcome
from shared_knowledge_base_fixtures import document, World

DOCUMENTS = {
    'adr/0001-pin-tools': document('Pin tools', type='adr', stage='accepted'),
    'adr/0002-draft': document('Draft', type='adr', stage='proposed'),
    'plans/20260101-work': document('Work', type='plan'),
}


def test_show_prints_the_full_document(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """The text of a listed document is printed whole, frontmatter included."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DOCUMENTS)

    completed = world.run('show', 'adr/0001-pin-tools')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert DOCUMENTS['adr/0001-pin-tools'] in completed.stdout
