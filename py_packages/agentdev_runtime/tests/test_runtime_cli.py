"""The command line's shape."""

from agentdev_runtime import cli
import pytest


def test_a_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        cli.main([])
    assert raised.value.code == 2


@pytest.mark.parametrize('command', ['xpra', 'firewall', 'settings'])
def test_a_removed_command_is_refused(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        cli.main([command])
    assert raised.value.code == 2
    assert 'usage: agentdev-runtime' in capsys.readouterr().err
