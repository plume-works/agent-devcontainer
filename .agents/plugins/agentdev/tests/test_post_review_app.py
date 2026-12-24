#!/usr/bin/env python3

"""Behavior tests for post-review posting as the review app that .agentdev.toml names."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from git_fixtures import outcome
import jwt
import pytest

SCRIPT_PATH = 'skills/pr-review/agent-code/post-review'
TOOLS = ('python3', 'uv', 'git')
CLIENT_ID = 'Iv23liClientId'
INSTALLATION_ID = 4242
APP_TOKEN = 'ghs_installationtoken'
REVIEW = {'id': 501, 'state': 'APPROVED'}
CONFIG = """\
[pr-review.review-app]
op-vault-id = "vault1"
op-item-id = "item1"
op-client-id-field = "Client ID"
"""
PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE_PEM = PRIVATE_KEY.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.TraditionalOpenSSL,
    serialization.NoEncryption(),
).decode()

STUB_HEADER = """
import json
import os
import sys

fixture = json.loads(open(os.environ['STUB_FIXTURE']).read())
arguments = sys.argv[1:]


def record(tool, **extra):
    entry = {'tool': tool, 'arguments': arguments, 'gh_token': os.environ.get('GH_TOKEN'), **extra}
    open(os.environ['STUB_FIXTURE'] + '.calls', 'a').write(json.dumps(entry) + '\\n')
"""

GH_STUB = """
if arguments[:1] == ['api']:
    record('gh', payload=json.loads(sys.stdin.read()))
    print(json.dumps(fixture['review']))
    sys.exit(0)
record('gh')
if arguments[:2] == ['auth', 'status']:
    sys.exit(1 if fixture.get('auth_fails') else 0)
if arguments[:2] == ['repo', 'view']:
    if fixture.get('repo_view_fails'):
        sys.exit(1)
    print('octo/repo')
    sys.exit(0)
if arguments[:2] == ['pr', 'view']:
    print('c' * 40)
    sys.exit(0)
sys.exit(1)
"""

OP_STUB = """
record('op')
if fixture.get('op_fails'):
    print('[ERROR] item not found', file=sys.stderr)
    sys.exit(1)
print(fixture['op'][arguments[1]])
"""

CURL_STUB = """
url = arguments[-1]
record('curl', stdin=sys.stdin.read())
if url.endswith('/installation'):
    if fixture.get('installation_not_json'):
        print('<html>maintenance</html>')
        sys.exit(0)
    if fixture.get('installation_fails'):
        print('{"message": "Not Found"}')
        sys.exit(22)
    print(json.dumps({'id': fixture['installation']}))
    sys.exit(0)
if url.endswith('/access_tokens'):
    if fixture.get('token_fails'):
        print('{"message": "Bad credentials"}')
        sys.exit(22)
    if fixture.get('token_missing'):
        print('{}')
        sys.exit(0)
    print(json.dumps({'token': fixture['token']}))
    sys.exit(0)
sys.exit(1)
"""


def make_fixture(**overrides: Any) -> dict[str, Any]:
    """Build stubs for a review app whose item, installation, and token all answer."""
    return {
        'review': REVIEW,
        'op': {
            'op://vault1/item1/Client ID': CLIENT_ID,
            'op://vault1/item1/private key': PRIVATE_PEM,
        },
        'installation': INSTALLATION_ID,
        'token': APP_TOKEN,
        **overrides,
    }


@pytest.fixture
def work(plugin_tmp_path: Path) -> Path:
    """Create a git checkout holding a summary file and the review-app config."""
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE')
    }
    subprocess.run(['git', 'init', '-q', str(plugin_tmp_path)], check=True, env=environment)
    (plugin_tmp_path / 'summary.md').write_text('Overall summary.\n')
    (plugin_tmp_path / '.agentdev.toml').write_text(CONFIG)
    return plugin_tmp_path


def run_script(
    plugin_root: Path,
    work: Path,
    fixture: dict[str, Any],
    stubbed: tuple[str, ...] = ('gh', 'op', 'curl'),
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run post-review in `work` with PATH limited to its tools and the `stubbed` stubs."""
    stubs = work / 'stub-bin'
    stubs.mkdir(exist_ok=True)
    for tool in TOOLS:
        found = shutil.which(tool)
        assert found is not None
        (stubs / tool).symlink_to(found)
    for name, body in (('gh', GH_STUB), ('op', OP_STUB), ('curl', CURL_STUB)):
        if name in stubbed:
            (stubs / name).write_text(f'#!{sys.executable}\n{STUB_HEADER}{body}')
            (stubs / name).chmod(0o755)
    (work / 'fixture.json').write_text(json.dumps(fixture))
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ('GH_TOKEN', 'GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE')
    }
    environment.update(PATH=str(stubs), STUB_FIXTURE=str(work / 'fixture.json'))
    environment.pop('AGENTDEV_REVIEW_GH_TOKEN', None)
    environment.update(extra_env or {})
    return subprocess.run(
        [
            str(plugin_root / SCRIPT_PATH),
            *('--pr', '7', '--event', 'APPROVE', '--summary-file', 'summary.md'),
        ],
        cwd=work,
        check=False,
        capture_output=True,
        text=True,
        env=environment,
    )


def calls(work: Path, tool: str | None = None) -> list[dict[str, Any]]:
    """Return every stub call, or only those of `tool`, in order."""
    path = work / 'fixture.json.calls'
    entries = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    return [entry for entry in entries if tool is None or entry['tool'] == tool]


def bearer(call: dict[str, Any]) -> str:
    """Return the JWT a curl call read from its standard input."""
    [token] = [
        line.removeprefix('Authorization: Bearer ')
        for line in call['stdin'].splitlines()
        if line.startswith('Authorization: Bearer ')
    ]
    return token


def review_posts(work: Path) -> list[dict[str, Any]]:
    """Return every review POST the gh stub received."""
    return [call for call in calls(work, 'gh') if call['arguments'][:1] == ['api']]


def test_configured_app_posts_with_installation_token(plugin_root: Path, work: Path) -> None:
    """Every gh call runs with the minted installation token once the app is configured."""
    completed = run_script(plugin_root, work, make_fixture())

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    gh_calls = calls(work, 'gh')
    assert [call['arguments'][:2] for call in gh_calls] == [
        ['repo', 'view'],
        ['auth', 'status'],
        ['pr', 'view'],
        ['api', 'repos/octo/repo/pulls/7/reviews'],
    ]
    assert [call['gh_token'] for call in gh_calls[1:]] == [APP_TOKEN] * 3
    assert [call['arguments'] for call in calls(work, 'op')] == [
        ['read', 'op://vault1/item1/Client ID'],
        ['read', 'op://vault1/item1/private key'],
    ]


def test_jwt_is_signed_by_the_item_key(plugin_root: Path, work: Path) -> None:
    """The Bearer JWT verifies with the item key's public key and names the Client ID."""
    run_script(plugin_root, work, make_fixture())

    curl_calls = calls(work, 'curl')
    assert len(curl_calls) == 2
    for call in curl_calls:
        claims = jwt.decode(bearer(call), PRIVATE_KEY.public_key(), algorithms=['RS256'])
        assert claims['iss'] == CLIENT_ID
        assert 0 < claims['exp'] - claims['iat'] <= 600


def test_token_is_limited_to_the_repository_and_pull_requests(
    plugin_root: Path, work: Path
) -> None:
    """The access-token request names only the reviewed repository and pull_requests write."""
    run_script(plugin_root, work, make_fixture())

    lookup, request = calls(work, 'curl')
    assert lookup['arguments'][-1] == 'https://api.github.com/repos/octo/repo/installation'
    assert request['arguments'][-1] == (
        f'https://api.github.com/app/installations/{INSTALLATION_ID}/access_tokens'
    )
    body = request['arguments'][request['arguments'].index('--data') + 1]
    assert json.loads(body) == {
        'repositories': ['repo'],
        'permissions': {'pull_requests': 'write'},
    }


def test_jwt_never_appears_in_curl_arguments(plugin_root: Path, work: Path) -> None:
    """The Authorization header reaches curl on standard input, not on its command line."""
    run_script(plugin_root, work, make_fixture())

    curl_calls = calls(work, 'curl')
    assert len(curl_calls) == 2
    for call in curl_calls:
        token = bearer(call)
        assert not any(token in argument for argument in call['arguments'])


@pytest.mark.parametrize('config', [None, '[other]\nkey = "value"\n'])
def test_without_review_app_table_gh_runs_without_gh_token(
    plugin_root: Path, work: Path, config: str | None
) -> None:
    """Without the file or the table, neither op nor curl runs and gh gets no token."""
    if config is None:
        (work / '.agentdev.toml').unlink()
    else:
        (work / '.agentdev.toml').write_text(config)

    completed = run_script(plugin_root, work, make_fixture())

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert calls(work, 'op') == []
    assert calls(work, 'curl') == []
    assert [call['gh_token'] for call in calls(work, 'gh')] == [None] * 4


@pytest.mark.parametrize(
    ('fixture', 'stubbed', 'message'),
    [
        (make_fixture(), ('gh', 'curl'), 'op CLI not found on PATH'),
        (make_fixture(op_fails=True), ('gh', 'op', 'curl'), 'op read op://vault1/item1/'),
        (make_fixture(installation_fails=True), ('gh', 'op', 'curl'),
         'GET /repos/octo/repo/installation failed'),
        (make_fixture(token_fails=True), ('gh', 'op', 'curl'),
         f'POST /app/installations/{INSTALLATION_ID}/access_tokens failed'),
        (make_fixture(op={'op://vault1/item1/Client ID': CLIENT_ID,
                          'op://vault1/item1/private key': 'not a key'}),
         ('gh', 'op', 'curl'), 'the private key cannot sign the JWT'),
        (make_fixture(token_missing=True), ('gh', 'op', 'curl'),
         'the access-token response holds no token'),
        (make_fixture(), ('gh', 'op'), 'curl not found on PATH.'),
        (make_fixture(installation_not_json=True), ('gh', 'op', 'curl'),
         'GET /repos/octo/repo/installation returned no JSON.'),
    ],
)  # fmt: skip
def test_token_failures_post_nothing(
    plugin_root: Path,
    work: Path,
    fixture: dict[str, Any],
    stubbed: tuple[str, ...],
    message: str,
) -> None:
    """No token ends the run with APP_TOKEN_FAILED and no review POST."""
    completed = run_script(plugin_root, work, fixture, stubbed)

    assert outcome(completed) == (4, 'RESULT=APP_TOKEN_FAILED')
    assert message in completed.stderr
    assert review_posts(work) == []


@pytest.mark.parametrize(
    ('config', 'message'),
    [
        ('[pr-review.review-app\n', 'is not valid TOML'),
        ('[pr-review.review-app]\nop-vault-id = "v"\nop-client-id-field = "Client ID"\n',
         'op-item-id'),
        ('pr-review = "x"\n', 'pr-review in'),
        ('[pr-review]\nreview-app = 1\n', '[pr-review.review-app] in'),
    ],
)  # fmt: skip
def test_invalid_review_app_table_is_a_preflight_error(
    plugin_root: Path, work: Path, config: str, message: str
) -> None:
    """A config that does not parse or lacks a key stops before op and the review POST."""
    (work / '.agentdev.toml').write_text(config)

    completed = run_script(plugin_root, work, make_fixture())

    assert outcome(completed) == (2, 'RESULT=PREFLIGHT_ERROR')
    assert message in completed.stderr
    assert calls(work, 'op') == []
    assert review_posts(work) == []


def add_remote(work: Path, name: str, url: str) -> None:
    """Give the checkout in `work` a remote `name` at `url`."""
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ('GIT_DIR', 'GIT_INDEX_FILE', 'GIT_WORK_TREE')
    }
    subprocess.run(
        ['git', '-C', str(work), 'remote', 'add', name, url], check=True, env=environment
    )


def test_repository_comes_from_gh_repo_view(plugin_root: Path, work: Path) -> None:
    """The repository gh repo view names wins over a fork origin, before minting."""
    add_remote(work, 'origin', 'https://github.com/fork-owner/repo.git')

    completed = run_script(plugin_root, work, make_fixture())

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    first = calls(work)[0]
    assert (first['tool'], first['arguments'][:2], first['gh_token']) == (
        'gh',
        ['repo', 'view'],
        None,
    )
    lookup = calls(work, 'curl')[0]
    assert lookup['arguments'][-1] == 'https://api.github.com/repos/octo/repo/installation'


@pytest.mark.parametrize(
    ('remotes', 'repo'),
    [
        ({'origin': 'https://github.com/octo/remote-repo.git'}, 'octo/remote-repo'),
        ({'origin': 'https://github.com/octo/remote-repo'}, 'octo/remote-repo'),
        ({'origin': 'git@github.com:octo/remote-repo.git'}, 'octo/remote-repo'),
        ({'origin': 'git@github.com:octo/remote-repo'}, 'octo/remote-repo'),
        ({'origin': 'ssh://git@github.com/octo/remote-repo.git'}, 'octo/remote-repo'),
        ({'origin': 'ssh://git@github.com/octo/remote-repo'}, 'octo/remote-repo'),
        ({'origin': 'git@github.com:fork-owner/remote-repo.git',
          'upstream': 'https://github.com/octo/remote-repo.git'}, 'octo/remote-repo'),
        ({'origin': 'git@github.com:octo/remote-repo.git',
          'mirror': 'https://github.com/other/remote-repo.git'}, 'octo/remote-repo'),
    ],
)  # fmt: skip
def test_repository_falls_back_to_git_remote(
    plugin_root: Path, work: Path, remotes: dict[str, str], repo: str
) -> None:
    """When gh repo view fails, origin names the repository, or upstream beside other remotes."""
    for name, url in remotes.items():
        add_remote(work, name, url)

    completed = run_script(plugin_root, work, make_fixture(repo_view_fails=True))

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    lookup, request = calls(work, 'curl')
    assert lookup['arguments'][-1] == f'https://api.github.com/repos/{repo}/installation'
    body = request['arguments'][request['arguments'].index('--data') + 1]
    assert json.loads(body)['repositories'] == [repo.split('/')[1]]
    [post] = review_posts(work)
    assert post['arguments'][1] == f'repos/{repo}/pulls/7/reviews'


@pytest.mark.parametrize(
    'remotes',
    [
        {},
        {'mirror': 'https://github.com/octo/remote-repo.git'},
        {'mirror': 'https://github.com/octo/remote-repo.git',
         'backup': 'https://github.com/octo/remote-repo.git'},
        {'origin': 'https://gitlab.com/octo/remote-repo.git'},
    ],
)  # fmt: skip
def test_unresolved_repository_posts_nothing(
    plugin_root: Path, work: Path, remotes: dict[str, str]
) -> None:
    """With gh repo view failing and no usable remote, the run stops before minting."""
    for name, url in remotes.items():
        add_remote(work, name, url)

    completed = run_script(plugin_root, work, make_fixture(repo_view_fails=True))

    assert outcome(completed) == (3, 'RESULT=GH_CALL_FAILED')
    assert 'Pass --repo <owner/name>.' in completed.stderr
    assert calls(work, 'op') == []
    assert review_posts(work) == []


def test_logged_out_gh_without_review_app_is_a_preflight_error(
    plugin_root: Path, work: Path
) -> None:
    """Without a review app, gh auth status runs before the repository is resolved."""
    (work / '.agentdev.toml').unlink()

    completed = run_script(plugin_root, work, make_fixture(auth_fails=True, repo_view_fails=True))

    assert outcome(completed) == (2, 'RESULT=PREFLIGHT_ERROR')
    assert 'gh is not authenticated.' in completed.stderr
    assert review_posts(work) == []


@pytest.mark.parametrize('config', [CONFIG, '[pr-review.review-app\n'])
def test_review_token_env_skips_review_app(plugin_root: Path, work: Path, config: str) -> None:
    """AGENTDEV_REVIEW_GH_TOKEN posts with that token and never reads .agentdev.toml."""
    (work / '.agentdev.toml').write_text(config)

    completed = run_script(
        plugin_root,
        work,
        make_fixture(),
        extra_env={'AGENTDEV_REVIEW_GH_TOKEN': 'ghs_override', 'GH_TOKEN': 'ghp_operator'},
    )

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert calls(work, 'op') == []
    assert calls(work, 'curl') == []
    assert {call['gh_token'] for call in calls(work, 'gh')} == {'ghs_override'}


def test_without_review_app_gh_uses_the_callers_gh_token(plugin_root: Path, work: Path) -> None:
    """With neither the override nor a table, gh runs with the GH_TOKEN the caller set."""
    (work / '.agentdev.toml').unlink()

    completed = run_script(
        plugin_root, work, make_fixture(), extra_env={'GH_TOKEN': 'ghp_operator'}
    )

    assert outcome(completed) == (0, 'RESULT=SUCCESS')
    assert calls(work, 'op') == []
    assert {call['gh_token'] for call in calls(work, 'gh')} == {'ghp_operator'}


def test_logged_out_gh_with_review_app_is_a_preflight_error(plugin_root: Path, work: Path) -> None:
    """With a review app, gh auth status runs after minting and stops before any review POST."""
    completed = run_script(plugin_root, work, make_fixture(auth_fails=True))

    assert outcome(completed) == (2, 'RESULT=PREFLIGHT_ERROR')
    assert 'gh is not authenticated.' in completed.stderr
    assert len(calls(work, 'curl')) == 2
    assert review_posts(work) == []
