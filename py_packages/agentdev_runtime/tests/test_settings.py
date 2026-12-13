"""The settings module: one default per variable."""

from agentdev_runtime.settings import BY_NAME, Settings, VARIABLES
import pytest


def test_every_variable_is_declared_once() -> None:
    names = [variable.name for variable in VARIABLES]
    assert len(names) == len(set(names))


def test_environment_wins_over_the_default() -> None:
    assert Settings({'AGENTDEV_LIFECYCLE_DIR': '/x'}).get('AGENTDEV_LIFECYCLE_DIR') == '/x'


def test_an_empty_value_takes_the_default() -> None:
    assert (
        Settings({'AGENTDEV_LIFECYCLE_DIR': ''}).get('AGENTDEV_LIFECYCLE_DIR')
        == '/var/lib/agentdev/lifecycle'
    )


def test_derived_defaults_follow_the_runtime_account() -> None:
    settings = Settings({'AGENTDEV_USER': 'dev'})
    assert settings.get('AGENTDEV_HOME') == '/home/dev'
    assert settings.get('CLAUDE_CONFIG_DIR') == '/home/dev/.claude'
    assert settings.get('OPENCODE_CONFIG_DIR') == '/home/dev/.config/opencode'


def test_securestorage_follows_the_claude_dir() -> None:
    settings = Settings({'AGENTDEV_CLAUDE_DIR': '/c'})
    assert settings.get('CLAUDE_SECURESTORAGE_CONFIG_DIR') == '/c'


def test_an_undeclared_variable_is_refused() -> None:
    with pytest.raises(KeyError):
        Settings({}).get('AGENTDEV_NOT_A_SETTING')


def test_numeric_defaults_parse() -> None:
    for variable in VARIABLES:
        default = variable.default
        if isinstance(default, str) and default.isdigit():
            assert float(Settings({}).get(variable.name)) == int(default)
    assert BY_NAME['AGENTDEV_READY_TIMEOUT'].default == '900'


def test_home_derived_defaults_follow_the_caller_home() -> None:
    settings = Settings({'AGENTDEV_USER': 'dev', 'HOME': '/sandbox'})
    assert settings.get('CLAUDE_CONFIG_DIR') == '/sandbox/.claude'
