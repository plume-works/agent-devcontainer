"""These tests make sure that a release without a build finds the image its history last built."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

import pytest
from scratch import TMP_ROOT

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / '.github/actions/docker/promote/tested-ancestor-digest.py'
IMAGE = 'registry.invalid/owner/image'

# Serves `buildx imagetools inspect <image>:<tag> --format ...` from $FAKE_REGISTRY/<tag>.
FAKE_DOCKER = """#!/usr/bin/env bash
set -euo pipefail
ref="$4"
file="${FAKE_REGISTRY}/${ref##*:}"
[[ -f "${file}" ]] || exit 1
read -r revision digest < "${file}"
if [[ "$6" == *Manifest* ]]; then
  printf '{"digest":"%s"}\\n' "${digest}"
else
  printf '{"linux/amd64":{"config":{"Labels":{"org.opencontainers.image.revision":"%s"}}}}\\n' \\
    "${revision}"
fi
"""


def _clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ['git', '-C', str(repo), *args],
        env=_clean_env(),
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()


@dataclass
class Fixture:
    repo: Path
    registry: Path
    bin_dir: Path
    shas: list[str]

    def push(self, sha: str, digest: str, revision: str | None = None) -> None:
        """Publish a sha-<short> image labelled with `revision` (default: `sha`)."""
        (self.registry / f'sha-{sha[:7]}').write_text(f'{revision or sha} {digest}\n')

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = _clean_env()
        env['PATH'] = f'{self.bin_dir}{os.pathsep}{env["PATH"]}'
        env['FAKE_REGISTRY'] = str(self.registry)
        return subprocess.run(
            [str(SCRIPT), IMAGE, *args], cwd=self.repo, env=env, text=True, capture_output=True
        )


@pytest.fixture
def fixture() -> Iterator[Fixture]:
    """Yield a repository with four commits, oldest first, and an empty registry."""
    TMP_ROOT.mkdir(exist_ok=True)
    root = TMP_ROOT / f'tested-ancestor-{uuid4().hex}'
    repo, registry, bin_dir = root / 'repo', root / 'registry', root / 'bin'
    for path in (repo, registry, bin_dir):
        path.mkdir(parents=True)
    docker = bin_dir / 'docker'
    docker.write_text(FAKE_DOCKER)
    docker.chmod(0o755)
    _git(repo, 'init', '-q')
    shas = []
    for n in range(4):
        _git(
            repo,
            '-c',
            'user.name=t',
            '-c',
            'user.email=t@example.invalid',
            'commit',
            '-q',
            '--allow-empty',
            '-m',
            str(n),
        )
        shas.append(_git(repo, 'rev-parse', 'HEAD'))
    yield Fixture(repo, registry, bin_dir, shas)
    shutil.rmtree(root)


def test_the_newest_built_ancestor_wins(fixture):
    fixture.push(fixture.shas[0], 'sha256:old')
    fixture.push(fixture.shas[1], 'sha256:new')
    result = fixture.run()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'sha256:new'


def test_an_image_of_head_itself_wins(fixture):
    fixture.push(fixture.shas[2], 'sha256:older')
    fixture.push(fixture.shas[3], 'sha256:head')
    assert fixture.run().stdout.strip() == 'sha256:head'


def test_an_image_labelled_with_another_commit_is_skipped(fixture):
    fixture.push(fixture.shas[0], 'sha256:real')
    fixture.push(fixture.shas[2], 'sha256:collision', revision='f' * 40)
    assert fixture.run().stdout.strip() == 'sha256:real'


def test_no_built_ancestor_fails(fixture):
    result = fixture.run()
    assert result.returncode != 0
    assert result.stdout == ''


def test_an_image_beyond_the_search_bound_is_not_found(fixture):
    fixture.push(fixture.shas[0], 'sha256:too-old')
    result = fixture.run('2')
    assert result.returncode != 0
    assert result.stdout == ''
