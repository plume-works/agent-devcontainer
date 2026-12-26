#!/usr/bin/env python3

"""Shared mock world for the shared-knowledge-base script tests: a main repository and a checkout."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess

from iwe_git_fixtures import git

SCRIPT = 'skills/shared-knowledge-base/agent-code/shared-knowledge-base'
MAIN_REPOSITORY = 'example/shared'
CONFIG = f'[shared-knowledge-base]\nrepo = "{MAIN_REPOSITORY}"\n'
DATA = 'docs/knowledge/data'


def document(title: str, **fields: str) -> str:
    """Return a made-up document with `fields` as its frontmatter."""
    lines = ''.join(f'{name}: {value}\n' for name, value in fields.items())
    return f'---\n{lines}---\n\n# {title}\n\nThe text of {title}.\n'


class World:
    """A directory that stands in for github.com, a main repository in it, and a checkout."""

    def __init__(self, plugin_root: Path, root: Path) -> None:
        self.script = plugin_root / SCRIPT
        self.github = root / 'github'
        self.main = self.github / MAIN_REPOSITORY
        self.main.mkdir(parents=True)
        git(self.main, 'init', '--initial-branch=main')
        self.checkout = root / 'checkout'
        self.checkout.mkdir()
        git(self.checkout, 'init', '--initial-branch=main')
        self.configure(CONFIG)
        self.temporary = root / 'temporary'
        self.temporary.mkdir()

    def configure(self, config: str | None) -> None:
        """Write the checkout's .agentdev.toml, or remove it for None."""
        path = self.checkout / '.agentdev.toml'
        if config is None:
            path.unlink()
        else:
            path.write_bytes(config.encode(errors='surrogateescape'))

    def publish(self, documents: dict[str, str], directory: str = DATA) -> None:
        """Commit `documents`, by ID, to the main repository."""
        for key, text in documents.items():
            path = self.main / directory / f'{key}.md'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode(errors='surrogateescape'))
        git(self.main, 'add', '.')
        git(self.main, 'commit', '-m', 'publish')

    def run(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        """Run the script in the checkout, with github.com sent to the scratch directory."""
        git_variables = ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE')
        env = {name: value for name, value in os.environ.items() if name not in git_variables}
        env |= {
            'GIT_CONFIG_COUNT': '1',
            'GIT_CONFIG_KEY_0': f'url.file://{self.github}/.insteadOf',
            'GIT_CONFIG_VALUE_0': 'https://github.com/',
            'TMPDIR': str(self.temporary),
        }
        return subprocess.run(
            [str(self.script), *arguments],
            cwd=self.checkout,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )


def sections(stdout: str) -> dict[str, list[str]]:
    """Return the lines that list printed under each heading."""
    found: dict[str, list[str]] = {}
    for block in stdout.split('\n== ')[1:]:
        heading, _, body = block.partition(' ==\n')
        found[heading] = [
            line for line in body.splitlines() if line and not line.startswith('RESULT=')
        ]
    return found
