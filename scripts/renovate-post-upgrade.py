#!/usr/bin/env python3
"""Renovate's one post-upgrade task: see ADR-0050."""

from __future__ import annotations

import os
import subprocess
import sys

# Declares the iwe that the hooks and .iwe/ migrations run: see ADR-0126.
TOOLCHAIN = 'mise.toml'
# A second iwe workspace: iwe at the root does not follow the links into it.
SCAFFOLD = '.agents/plugins/agentdev-iwe/skills/iwe-bootstrap/assets'


def run(*command: str, check: bool = True, cwd: str | None = None) -> int:
    return subprocess.run(command, check=check, cwd=cwd).returncode


def changed_files() -> list[str]:
    """Return Renovate's uncommitted edits in its clone: the bump against HEAD."""
    tracked = subprocess.run(
        ['git', 'diff', '--name-only', '--diff-filter=d', 'HEAD'],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    untracked = subprocess.run(
        ['git', 'ls-files', '--others', '--exclude-standard'],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    return [*tracked, *untracked]


def main() -> int:
    root = subprocess.run(
        ['git', 'rev-parse', '--show-toplevel'], check=True, capture_output=True, text=True
    ).stdout.strip()
    os.chdir(root)
    changed = changed_files()
    if not changed:
        return 0
    # Every hook runs its tool through `mise exec`, which reads only trusted config: ADR-0114.
    os.environ['MISE_TRUSTED_CONFIG_PATHS'] = root
    # The job installed the old iwe; the bumped one migrates .iwe/ and runs the hooks' `iwe`.
    locked: tuple[str, ...] = ()
    if TOOLCHAIN in changed:
        locked = ('mise', 'exec', '--locked', '--')
        run(*locked, 'iwe', 'normalize')
        run(*locked, 'iwe', 'normalize', cwd=SCAFFOLD)
    # pre-commit through uv, not the toolchain's copy: see ADR-0050.
    # Post-upgrade runs on the base branch; the guard is for commits. iwe-normalize fails on any
    # uncommitted change, and the bump itself is one.
    skips = 'no-commit-to-branch,iwe-normalize'
    skip = os.environ.get('SKIP')
    os.environ['SKIP'] = f'{skip},{skips}' if skip else skips
    pre_commit = (*locked, 'uv', 'run', '--frozen', 'pre-commit', 'run', '--files')
    if run(*pre_commit, *changed_files(), check=False):
        run(*pre_commit, *changed_files())
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
