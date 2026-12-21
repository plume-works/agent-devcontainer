"""The container environment the root bootstrap hands to the image's systemd units."""

import getpass
import os
from pathlib import Path
import subprocess

from agentdev_runtime import bootstrap, trust
import pytest


def test_the_container_environment_is_read_from_a_nul_separated_environ(tmp_path: Path) -> None:
    environ = tmp_path / 'environ'
    environ.write_bytes(b'A=1\0B=two=parts\0EMPTY=\0junk\0')

    assert bootstrap.container_environment(environ) == {'A': '1', 'B': 'two=parts', 'EMPTY': ''}


def test_per_process_and_malformed_names_are_not_forwarded(tmp_path: Path) -> None:
    target = tmp_path / 'run/container.env'
    environ = {'HOME': '/root', 'TERM': 'xterm', 'KEEP_ME': 'x', 'bad-name': 'y'}

    bootstrap.write_environment_file(environ, target, os.getgid())

    assert target.read_text() == 'KEEP_ME="x"\n'
    assert oct(target.stat().st_mode & 0o777) == '0o640'


def test_quoted_values_read_back_unchanged(tmp_path: Path) -> None:
    """Systemd reads a double-quoted value with the shell's escapes; shlex follows the same rules."""
    value = 'a "quoted" $HOME `tick` back\\slash\nsecond line'
    target = tmp_path / 'container.env'

    bootstrap.write_environment_file({'TRICKY': value}, target, os.getgid())

    shown = subprocess.run(
        ['sh', '-c', '. "$1" && printf %s "$TRICKY"', 'sh', str(target)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert shown.stdout == value


def test_the_bootstrap_runs_no_firewall_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = tmp_path / 'calls'
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    for name in ('iptables', 'ip6tables', 'ipset'):
        (bin_dir / name).write_text(f'#!/bin/sh\necho {name} >> "{calls}"\n')
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv('PATH', f'{bin_dir}:{os.environ["PATH"]}')
    auth = tmp_path / 'auth'
    (auth / 'claude').mkdir(parents=True)
    environ = {
        'ENABLE_FIREWALL': 'true',
        'AGENTDEV_USER': getpass.getuser(),
        'AGENTDEV_AGENTS_AUTH_DIR': str(auth),
        'AGENTDEV_LIFECYCLE_DIR': str(tmp_path / 'lifecycle'),
        'AGENTDEV_EXTRA_CA_CERTS': str(tmp_path / 'no-extra-ca.crt'),
    }
    monkeypatch.setattr(bootstrap, 'container_environment', lambda: environ)
    environment_file = tmp_path / 'run/container.env'
    monkeypatch.setattr(bootstrap.run, '__defaults__', (environment_file,))
    real_install = trust.install
    monkeypatch.setattr(
        trust, 'install', lambda source: real_install(source, store_dir=tmp_path / 'store')
    )

    assert bootstrap.main([]) == 0
    assert 'ENABLE_FIREWALL="true"' in environment_file.read_text()
    assert not calls.exists()
