"""Run the `hub-order` script in made-up knowledge graph repositories."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

CONFIG = '[workspace]\npath = "docs/knowledge"\n\n[schemas.hub]\nmatch = ["data/plans"]\n'
HUB = '---\ntype: hub\n---\n\n# Plans\n\n'


@pytest.fixture
def repository(plugin_tmp_path: Path) -> Path:
    """Return a repository whose `.iwe/config.toml` binds the `data/plans` hub."""
    (plugin_tmp_path / '.iwe').mkdir()
    (plugin_tmp_path / '.iwe' / 'config.toml').write_text(CONFIG)
    (plugin_tmp_path / 'docs' / 'knowledge' / 'data').mkdir(parents=True)
    return plugin_tmp_path


def write_hub(repository: Path, links: str, key: str = 'plans') -> None:
    """Write a hub document with the given body under the repository's graph."""
    (repository / 'docs' / 'knowledge' / 'data' / f'{key}.md').write_text(HUB + links)


def run(repository: Path, plugin_root: Path) -> subprocess.CompletedProcess[str]:
    """Run the script from the repository root."""
    return subprocess.run(
        [plugin_root / 'bin' / 'hub-order'],
        cwd=repository,
        capture_output=True,
        text=True,
        check=False,
    )


def test_sorted_hub_passes_ignoring_date_prefixes(repository: Path, plugin_root: Path) -> None:
    """Plans sort by slug, not by the date they were filed."""
    write_hub(repository, '[Alpha](plans/20261231-alpha.md)\n\n[Beta](plans/20260101-beta.md)\n')

    result = run(repository, plugin_root)

    assert (result.returncode, result.stdout) == (0, '')


def test_out_of_order_link_is_named(repository: Path, plugin_root: Path) -> None:
    """The first link that sorts before the link above it is named, a wrapped one included."""
    write_hub(
        repository,
        '[Beta](plans/20260101-beta.md)\n\n'
        '[Alpha, wrapped\nacross lines](plans/20261231-alpha.md)\n\n'
        '[Gamma](plans/20260601-gamma.md)\n\n'
        '[Delta](plans/20260601-delta.md)\n',
    )

    result = run(repository, plugin_root)

    assert result.returncode == 1
    assert result.stdout == 'data/plans: plans/20261231-alpha.md is out of order\n'


def test_unbound_hub_is_reported(repository: Path, plugin_root: Path) -> None:
    """A `type: hub` document that `[schemas.hub]` does not name is reported."""
    write_hub(repository, '')
    write_hub(repository, '', key='bugs')

    result = run(repository, plugin_root)

    assert result.returncode == 1
    assert result.stdout.startswith('data/bugs: type: hub, but [schemas.hub]')
