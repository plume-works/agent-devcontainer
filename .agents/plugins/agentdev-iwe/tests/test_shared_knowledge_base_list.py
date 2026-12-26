#!/usr/bin/env python3

"""Behavior tests for shared-knowledge-base list."""

from __future__ import annotations

from pathlib import Path

from iwe_git_fixtures import git, outcome
import pytest
from shared_knowledge_base_fixtures import DATA, document, MAIN_REPOSITORY, sections, World

DECISION = {'adr/0001-pin-tools': document('Pin tools', type='adr', stage='accepted')}


def test_list_groups_documents_with_decisions_first(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """Each document is one line under its group, and accepted decisions lead as binding."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(
        DECISION
        | {
            'guides/cut-release': document(
                'Cut a release', type='guide', description='The steps.'
            ),
            'findings/slow-start': document('Slow start', type='finding', description=''),
            'as-built/registry': document('Registry as built', type='as-built'),
            'glossary': document('Glossary', type='tracker'),
        }
    )

    completed = world.run('list')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    commit = git(world.main, 'rev-parse', 'HEAD')
    assert completed.stdout.startswith(f'REPO={MAIN_REPOSITORY}\nCOMMIT={commit}\n')
    assert list(sections(completed.stdout).items()) == [
        ('Binding decisions', ['adr/0001-pin-tools — Pin tools']),
        ('Guides', ['guides/cut-release — Cut a release: The steps.']),
        ('Findings', ['findings/slow-start — Slow start']),
        ('As-built records', ['as-built/registry — Registry as built']),
        ('Glossary', ['glossary — Glossary']),
    ]


def test_list_prints_none_for_an_empty_group(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """A group without a document keeps its heading and says none."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DECISION)

    groups = sections(world.run('list').stdout)

    assert groups.pop('Binding decisions') != ['none']
    assert set(map(tuple, groups.values())) == {('none',)}


def test_list_leaves_out_decisions_that_are_not_accepted(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """Only a decision in force is binding."""
    world = World(plugin_root, plugin_tmp_path)
    stages = ('proposed', 'rejected', 'superseded', 'deprecated')
    world.publish(
        DECISION
        | {f'adr/000{n}-{s}': document(s, type='adr', stage=s) for n, s in enumerate(stages, 2)}
    )

    groups = sections(world.run('list').stdout)

    assert groups['Binding decisions'] == ['adr/0001-pin-tools — Pin tools']


@pytest.mark.parametrize(
    ('key', 'fields'),
    [
        ('plans/20260101-work', {'type': 'plan'}),
        ('bugs/broken', {'type': 'bug', 'stage': 'pending'}),
        ('backlog/chore', {'type': 'task', 'stage': 'pending'}),
        ('someday/idea', {'type': 'someday'}),
        ('releases/1.0.0', {'type': 'release'}),
        ('archive/next-release/adr/0002-old', {'type': 'adr', 'stage': 'accepted'}),
    ],
)
def test_list_leaves_out_work_items(
    plugin_root: Path, plugin_tmp_path: Path, key: str, fields: dict[str, str]
) -> None:
    """The main repository's own work and its archive are not shared knowledge."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DECISION | {key: document('Private work', **fields)})

    completed = world.run('list')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert 'adr/0001-pin-tools' in completed.stdout
    assert 'Private work' not in completed.stdout


def test_list_reads_the_latest_commit(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """A decision published after a lookup is in the next one."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DECISION)
    before = sections(world.run('list').stdout)['Binding decisions']
    world.publish({'adr/0002-new': document('New rule', type='adr', stage='accepted')})

    after = sections(world.run('list').stdout)['Binding decisions']

    assert after == [*before, 'adr/0002-new — New rule']


def test_list_deletes_its_clone(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """A finished run leaves no directory behind; uv keeps a lock file of its own there."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DECISION)

    completed = world.run('list')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert [path for path in world.temporary.iterdir() if path.is_dir()] == []


def test_unreachable_main_repository_is_fetch_failed(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """A failed clone is not an empty knowledge base, and Git's error stays visible."""
    world = World(plugin_root, plugin_tmp_path)
    world.configure('[shared-knowledge-base]\nrepo = "example/missing"\n')

    completed = world.run('list')

    assert outcome(completed) == (4, 'RESULT=FETCH_FAILED')
    assert sections(completed.stdout) == {}
    assert 'fatal:' in completed.stderr


def test_main_repository_without_knowledge_base_is_a_preflight_error(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """A repository without docs/knowledge/data/ is named as the problem."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish({'README': '# Not a knowledge base\n'}, directory='.')

    completed = world.run('list')

    assert outcome(completed) == (2, 'RESULT=PREFLIGHT_ERROR')
    assert MAIN_REPOSITORY in completed.stderr
    assert sections(completed.stdout) == {}


@pytest.mark.parametrize(
    'text',
    [
        '---\nstage: accepted\n---\n\n# Caf\udce9\n',
        '---\nstage: [accepted\n---\n\n# Pin images\n',
        '---\n- accepted\n---\n\n# Pin images\n',
        '---\n\n---\n\n# Pin images\n',
        '---\nstage: accepted\n\n# Pin images\n',
        '# Pin images\n',
    ],
    ids=['not-utf-8', 'not-yaml', 'not-a-mapping', 'empty', 'not-closed', 'no-frontmatter'],
)
def test_list_names_an_unreadable_document(
    plugin_root: Path, plugin_tmp_path: Path, text: str
) -> None:
    """One damaged document is reported and does not hide the others."""
    world = World(plugin_root, plugin_tmp_path)
    world.publish(DECISION | {'adr/0002-pin-images': text})

    completed = world.run('list')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert sections(completed.stdout)['Binding decisions'] == ['adr/0001-pin-tools — Pin tools']
    assert 'adr/0002-pin-images' in completed.stderr


def test_list_takes_the_title_from_the_body(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """A comment in the frontmatter is not the title of the document."""
    world = World(plugin_root, plugin_tmp_path)
    text = '---\n# set by ship\nstage: accepted\n---\n\n# Pin tools\n'
    world.publish({'adr/0001-pin-tools': text})

    groups = sections(world.run('list').stdout)

    assert groups['Binding decisions'] == ['adr/0001-pin-tools — Pin tools']


def test_list_names_a_dangling_link(plugin_root: Path, plugin_tmp_path: Path) -> None:
    """A link without a target is reported and does not hide the others."""
    world = World(plugin_root, plugin_tmp_path)
    link = world.main / DATA / 'guides/old.md'
    link.parent.mkdir(parents=True)
    link.symlink_to('removed.md')
    world.publish(DECISION)

    completed = world.run('list')

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert sections(completed.stdout)['Binding decisions'] == ['adr/0001-pin-tools — Pin tools']
    assert 'guides/old' in completed.stderr


def test_list_keeps_an_untitled_document_on_one_line(
    plugin_root: Path, plugin_tmp_path: Path
) -> None:
    """The ID stands in for a missing title, and a description never breaks the line."""
    world = World(plugin_root, plugin_tmp_path)
    text = '---\ndescription: |\n  first\n  second\n---\n\nNo title.\n'
    world.publish({'guides/untitled': text})

    groups = sections(world.run('list').stdout)

    assert groups['Guides'] == ['guides/untitled — guides/untitled: first second']
