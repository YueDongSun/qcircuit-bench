# Agent image. Python 3.12 matches .python-version.
# pyproject.toml has no runtime dependencies, so this image does not
# install numpy, scipy, Qiskit, or Cirq. See docs/adr/0003-tooling.md
# and docs/adr/0004-harbor-task-package.md.
FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c

COPY --from=ghcr.io/astral-sh/uv:0.9.7 /uv /usr/local/bin/uv

WORKDIR /task
