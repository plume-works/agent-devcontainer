#!/usr/bin/env python3

"""Behavior tests for shared-knowledge-base show."""

from __future__ import annotations

from pathlib import Path

from iwe_git_fixtures import outcome
import pytest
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


@pytest.mark.parametrize(
    'key', ['adr/0009-unknown', 'adr/0002-draft', 'plans/20260101-work', '../../../README']
)
def test_show_refuses_an_id_that_list_does_not_print(
    plugin_root: Path, plugin_tmp_path: Path, key: str
) -> None:
    """An ID outside the list prints no document, even when its file exists."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DOCUMENTS)
    world.publish({'README': '# Main\n'}, directory='.')

    completed = world.run('show', key)

    assert outcome(completed) == (5, 'RESULT=DOCUMENT_NOT_FOUND')
    assert '# ' not in completed.stdout


def test_show_prints_a_document_beside_an_unreadable_one(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """A damaged document does not block the lookup of another one."""
    world = World(plugin_root, plugin_tmp_path)
    text = document('Pin tools', type='adr', stage='accepted')
    world.publish({'adr/0001-pin-tools': text, 'guides/broken': '---\nstage: [\n---\n'})

    completed = world.run('show', 'adr/0001-pin-tools')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert text.rstrip() in completed.stdout
