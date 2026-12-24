# agentdev-runtime

The `agentdev-runtime` command line runs inside the `agentdev-devcontainer`
image: the root bootstrap that `agentdev-bootstrap.service` runs, the health
probes that read systemd's unit states, and the Dev Container lifecycle
commands. systemd supervises the services. The image installs it as a uv tool
under `/opt/uv-tools` with the entry point on `/usr/local/bin`.

`agentdev-runtime project sync` first installs the tools that the checkout
declares: it runs the checkout's `scripts/install-toolchain`, which links them
into `~/.local/bin`. Then it runs `uv sync`.

Run the tests from the repository root with
`uv run pytest py_packages/agentdev_runtime`.
