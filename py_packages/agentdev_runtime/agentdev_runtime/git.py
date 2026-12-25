"""Git trust for the checkout."""

from __future__ import annotations

import shutil
import subprocess
import sys

from agentdev_runtime import settings as env


def safe_directory(settings: env.Settings) -> int:
    """Trust the checkout, which a different UID than the one running git may own."""
    workspace = settings.get('DEV_WORKSPACE_FOLDER')
    if shutil.which('git') is None:
        print('git not found')
    listed = subprocess.run(
        ['git', 'config', '--global', '--get-all', 'safe.directory'],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.splitlines()
    if workspace not in listed:
        subprocess.run(
            ['git', 'config', '--global', '--add', 'safe.directory', workspace], check=True
        )
    return 0


def main(argv: list[str]) -> int:
    settings = env.Settings()
    if argv == ['safe-directory']:
        return safe_directory(settings)
    print('usage: agentdev-runtime git safe-directory', file=sys.stderr)
    return 2
