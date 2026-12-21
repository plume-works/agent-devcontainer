#!/usr/bin/env python3
"""
Print the digest of the newest image built from HEAD or a first-parent ancestor of it.

Usage: tested-ancestor-digest.py <image without tag> [max commits to search, default 200]
See ADR-0118.
"""

from __future__ import annotations

from collections.abc import Iterator
import json
import subprocess
import sys

REVISION_LABEL = 'org.opencontainers.image.revision'


def _git(*args: str) -> str:
    """Return the stripped stdout of a git command."""
    return subprocess.run(
        ['git', *args], check=True, text=True, capture_output=True
    ).stdout.strip()


def _inspect(ref: str, field: str) -> object | None:
    """Return one field of the image at `ref` as parsed JSON, or None when it is not there."""
    result = subprocess.run(
        ['docker', 'buildx', 'imagetools', 'inspect', ref, '--format', f'{{{{json .{field}}}}}'],
        text=True,
        capture_output=True,
    )
    return json.loads(result.stdout) if result.returncode == 0 else None


def _labels(node: object) -> Iterator[dict]:
    """Yield every Labels mapping of an image config, whatever the platform nesting."""
    if isinstance(node, dict):
        if isinstance(node.get('Labels'), dict):
            yield node['Labels']
        for value in node.values():
            yield from _labels(value)
    elif isinstance(node, list):
        for value in node:
            yield from _labels(value)


def tested_digest(image: str, max_commits: int) -> str | None:
    """Return the digest of the newest image built from HEAD's first-parent history."""
    shas = _git('rev-list', '--first-parent', f'--max-count={max_commits}', 'HEAD').split()
    for sha in shas:
        # docker/metadata-action's type=sha tag always uses exactly 7 characters.
        ref = f'{image}:sha-{sha[:7]}'
        config = _inspect(ref, 'Image')
        if config is None:
            continue
        revision = next(
            (labels[REVISION_LABEL] for labels in _labels(config) if REVISION_LABEL in labels),
            None,
        )
        # A short sha can collide; only an image labelled with this exact commit counts.
        if revision != sha:
            continue
        manifest = _inspect(ref, 'Manifest')
        if isinstance(manifest, dict) and manifest.get('digest'):
            return manifest['digest']
    return None


def main(argv: list[str]) -> int:
    """Print the digest, or explain on stderr why there is none."""
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    image = argv[1]
    max_commits = int(argv[2]) if len(argv) == 3 else 200
    digest = tested_digest(image, max_commits)
    if digest is None:
        print(
            f'No image of {image} built from the last {max_commits} commits of HEAD',
            file=sys.stderr,
        )
        return 1
    print(digest)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
