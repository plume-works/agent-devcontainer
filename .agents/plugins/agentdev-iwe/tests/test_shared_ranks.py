"""Run the `shared-ranks` script in a made-up knowledge graph."""

from __future__ import annotations

from pathlib import Path
import subprocess


def write(root: Path, relative: str, frontmatter: str) -> None:
    """Write a graph document with the given frontmatter lines."""
    path = root / 'docs' / 'knowledge' / 'data' / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'---\n{frontmatter}---\n\n# Item\n\nrank: 100 in the body\n')


def test_shared_ranks_are_named_and_pass(plugin_tmp_path: Path, plugin_root: Path) -> None:
    """Each rank set by more than one document is printed with its keys, and the run passes."""
    write(plugin_tmp_path, 'plans/20260101-beta.md', 'type: plan\nrank: 100\n')
    write(plugin_tmp_path, 'bugs/alpha.md', 'type: bug\nrank: 100 # first\n')
    write(plugin_tmp_path, 'backlog/gamma.md', 'type: task\nrank: 200\n')
    write(plugin_tmp_path, 'backlog/delta.md', 'type: task\n')

    result = subprocess.run(
        [plugin_root / 'bin' / 'shared-ranks'],
        cwd=plugin_tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == 'rank 100 is shared by data/bugs/alpha, data/plans/20260101-beta\n'
