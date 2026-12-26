"""Tests for scripts/install-toolchain, run against a stubbed mise in a fixture checkout."""

from collections.abc import Iterator
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from uuid import uuid4

import pytest
from scratch import TMP_ROOT

SCRIPT = Path(__file__).parents[2] / 'scripts/install-toolchain'
PIN = re.compile(r'^readonly MISE_(X64|ARM64)="(\S+) [0-9a-f]{64}"$', re.MULTILINE)

# Logs its arguments and the settings it ran with; `bin-paths` prints $TOOL_DIRS.
MISE_STUB = """#!/bin/sh
echo "mise $* | cwd=$PWD trusted=$MISE_TRUSTED_CONFIG_PATHS ceiling=$MISE_CEILING_PATHS \
global=$MISE_GLOBAL_CONFIG_FILE" >> "$CALLS"
if [ "$1" = bin-paths ]; then printf '%s\\n' $TOOL_DIRS; fi
"""


@pytest.fixture
def scratch() -> Iterator[Path]:
    """Yield a fresh scratch directory under real /tmp."""
    path = TMP_ROOT / f'install-toolchain-{uuid4().hex}'
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path)


def stub(directory: Path, name: str, body: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(body)
    (directory / name).chmod(0o755)


def checkout(scratch: Path, pins: dict[str, str]) -> Path:
    """Copy the script into a fixture checkout, each pinned digest named in PINS replaced."""
    root = scratch / 'repo'
    (root / 'scripts').mkdir(parents=True)
    target = root / 'scripts/install-toolchain'
    shutil.copy(SCRIPT, target)
    text = target.read_text()
    for arch, digest in pins.items():
        text = PIN.sub(
            lambda pin, arch=arch, digest=digest: (
                f'readonly MISE_{arch}="{pin[2]} {digest}"' if pin[1] == arch else pin[0]
            ),
            text,
        )
    target.write_text(text)
    return root


def run(
    scratch: Path, stubs: Path, *args: str, pins: dict[str, str] | None = None, **env: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(checkout(scratch, pins or {}) / 'scripts/install-toolchain'), *args],
        env={'PATH': f'{stubs}:/usr/bin:/bin', 'CALLS': str(scratch / 'calls'), **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_installs_from_the_checkout_and_links_every_executable(scratch: Path) -> None:
    """Only the checkout's lists are installed, locked; each tool's executables are linked."""
    stubs = scratch / 'stubs'
    stub(stubs, 'mise', MISE_STUB)
    first, second = scratch / 'installs/a/bin', scratch / 'installs/b'
    stub(first, 'alpha', '#!/bin/sh\n')
    stub(second, 'beta', '#!/bin/sh\n')
    (second / 'LICENSE').write_text('not a tool')
    bin_dir = scratch / 'out'

    result = run(scratch, stubs, str(bin_dir), TOOL_DIRS=f'{first} {second}')

    assert result.returncode == 0, result.stderr
    root = scratch / 'repo'
    settings = f'cwd={root} trusted={root} ceiling={scratch} global={root}/mise.toml'
    assert (scratch / 'calls').read_text().splitlines() == [
        f'mise install --locked | {settings}',
        f'mise bin-paths | {settings}',
    ]
    assert sorted(path.name for path in bin_dir.iterdir()) == ['alpha', 'beta']
    assert os.readlink(bin_dir / 'alpha') == str(first / 'alpha')


def test_a_repeated_install_replaces_no_link(scratch: Path) -> None:
    """An attach may rerun the install while agents use the tools."""
    stubs, tools, bin_dir = scratch / 'stubs', scratch / 'installs/a', scratch / 'out'
    stub(stubs, 'mise', MISE_STUB)
    stub(tools, 'alpha', '#!/bin/sh\n')
    assert run(scratch, stubs, str(bin_dir), TOOL_DIRS=str(tools)).returncode == 0
    before = (bin_dir / 'alpha').lstat()

    again = subprocess.run(
        [str(scratch / 'repo/scripts/install-toolchain'), str(bin_dir)],
        env={
            'PATH': f'{stubs}:/usr/bin:/bin',
            'CALLS': str(scratch / 'calls'),
            'TOOL_DIRS': str(tools),
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert again.returncode == 0, again.stderr
    after = (bin_dir / 'alpha').lstat()
    assert (after.st_ino, after.st_ctime_ns) == (before.st_ino, before.st_ctime_ns)


def test_iwec_is_not_linked(scratch: Path) -> None:
    """The iwe release's MCP server stays unlinked: see ADR-0004."""
    stubs = scratch / 'stubs'
    stub(stubs, 'mise', MISE_STUB)
    iwe = scratch / 'installs/iwe'
    for name in ('iwe', 'iwec', 'iwes'):
        stub(iwe, name, '#!/bin/sh\n')
    bin_dir = scratch / 'out'

    result = run(scratch, stubs, str(bin_dir), TOOL_DIRS=str(iwe))

    assert result.returncode == 0, result.stderr
    assert sorted(path.name for path in bin_dir.iterdir()) == ['iwe', 'iwes']


def test_a_failed_install_links_nothing(scratch: Path) -> None:
    stubs = scratch / 'stubs'
    stub(stubs, 'mise', '#!/bin/sh\n[ "$1" != install ] || exit 3\necho /nowhere\n')
    bin_dir = scratch / 'out'

    result = run(scratch, stubs, str(bin_dir))

    assert result.returncode == 3
    assert list(bin_dir.iterdir()) == []


def test_without_mise_off_linux_it_asks_for_mise(scratch: Path) -> None:
    stubs = scratch / 'stubs'
    stub(stubs, 'uname', '#!/bin/sh\necho Darwin\n')

    result = run(scratch, stubs, str(scratch / 'out'), PATH=str(stubs) + ':/usr/bin:/bin')

    assert result.returncode == 1
    assert 'brew install mise' in result.stderr


def release_stubs(scratch: Path, stubs: Path, release: Path, machine: str = 'x86_64') -> None:
    """Serve release assets from a directory: curl -o TARGET URL logs URL, copies its basename."""
    log = scratch / 'fetched'
    stub(stubs, 'curl', f'#!/bin/sh\necho "$4" >> "{log}"\ncp "{release}/$(basename "$4")" "$3"\n')
    stub(stubs, 'uname', f'#!/bin/sh\n[ "$1" = -m ] && echo {machine} || echo Linux\n')


def fetched(scratch: Path) -> list[str]:
    return [
        '/'.join(url.rsplit('/', 2)[1:]) for url in (scratch / 'fetched').read_text().splitlines()
    ]


@pytest.mark.parametrize('machine, arch', [('x86_64', 'x64'), ('aarch64', 'arm64')])
def test_without_mise_on_linux_it_installs_the_pinned_release(
    scratch: Path, machine: str, arch: str
) -> None:
    """The release asset for the host's architecture is installed when it matches the pin."""
    stubs, release = scratch / 'stubs', scratch / 'release'
    release_stubs(scratch, stubs, release, machine)
    asset = f'mise-{pinned_tag(arch)}-linux-{arch}-musl'
    stub(release, asset, MISE_STUB.replace('if [ "$1"', 'if [ "$1" = never ] && [ "$1"'))
    digest = hashlib.sha256((release / asset).read_bytes()).hexdigest()
    bin_dir = scratch / 'out'

    other = 'ARM64' if arch == 'x64' else 'X64'
    pins = {arch.upper(): digest, other: '0' * 64}

    result = run(scratch, stubs, str(bin_dir), pins=pins)

    assert result.returncode == 0, result.stderr
    assert (bin_dir / 'mise').read_bytes() == (release / asset).read_bytes()
    assert (scratch / 'calls').read_text().startswith('mise install --locked')
    assert fetched(scratch) == [f'{pinned_tag(arch)}/{asset}']


def test_without_mise_on_linux_a_digest_mismatch_installs_nothing(scratch: Path) -> None:
    """An asset that differs from the pinned digest is refused, whatever the release lists."""
    stubs, release = scratch / 'stubs', scratch / 'release'
    release_stubs(scratch, stubs, release)
    asset = f'mise-{pinned_tag("x64")}-linux-x64-musl'
    stub(release, asset, '#!/bin/sh\n')
    digest = hashlib.sha256((release / asset).read_bytes()).hexdigest()
    (release / 'SHASUMS256.txt').write_text(f'{digest}  ./{asset}\n')
    bin_dir = scratch / 'out'

    result = run(scratch, stubs, str(bin_dir))

    assert result.returncode == 1
    assert 'checksum mismatch' in result.stderr
    assert not (bin_dir / 'mise').exists()
    assert fetched(scratch) == [f'{pinned_tag("x64")}/{asset}']


def pinned_tag(arch: str) -> str:
    """Return the release tag the script pins for ARCH, which the asset name follows."""
    return {pin[1]: pin[2] for pin in PIN.finditer(SCRIPT.read_text())}[arch.upper()]
