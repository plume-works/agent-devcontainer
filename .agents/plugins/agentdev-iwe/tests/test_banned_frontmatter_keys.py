"""Run the `banned-frontmatter-keys` script on made-up graph documents."""

from __future__ import annotations

import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess

import pytest

# The parametrization needs the keys at collection, before the `plugin_root` fixture exists.
SCRIPT = str(Path(__file__).resolve().parents[1] / 'bin' / 'banned-frontmatter-keys')
_LOADER = importlib.machinery.SourceFileLoader('banned_frontmatter_keys', SCRIPT)
_SPEC = importlib.util.spec_from_file_location('banned_frontmatter_keys', SCRIPT, loader=_LOADER)
assert _SPEC and _SPEC.loader
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
BANNED_KEYS = _MODULE.BANNED_KEYS


@pytest.mark.parametrize('key', BANNED_KEYS)
def test_a_banned_key_is_named(plugin_tmp_path: Path, plugin_root: Path, key: str) -> None:
    """A top-level banned key is reported; body text and nested keys are not."""
    old = plugin_tmp_path / 'old.md'
    old.write_text(f'---\ntype: feature\nstage: deprecated\n{key}: x\n---\n# Old\n')
    clean = plugin_tmp_path / 'clean.md'
    clean.write_text(
        f'---\ntype: note\nsources:\n- resource: a\n  {key}: ignored\n---\n# Clean\n\n{key}: body\n'
    )
    bare = plugin_tmp_path / 'index.md'
    bare.write_text('# No frontmatter\n')

    result = subprocess.run(
        [plugin_root / 'bin' / 'banned-frontmatter-keys', old, clean, bare],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert result.stdout == f'{old}: {key}\n'
