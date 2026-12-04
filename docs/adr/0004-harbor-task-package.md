# 4. Harbor task package

Date: 2026-12-04

## Status

Accepted

## Context

ADR 0002 fixes the task directory and the local validate gate. It leaves the
upstream Terminal-Bench metadata for a later runner. Harbor is now that
runner. Its current public contract (schema 1.4) is:

- `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`,
  `tests/test.sh` ([task overview](https://docs.harborframework.com/tasks/overview))
- `schema_version = "1.4"`, with qcbench fields free to live under `[metadata]`
  ([configuration](https://docs.harborframework.com/tasks/configuration))
- `tests/test.sh` writes a numeric reward to `/logs/verifier/reward.txt`
  ([verifier](https://docs.harborframework.com/tasks/verifier))
- a separate verifier is the `harbor task init` default; `tests/Dockerfile`
  bundles the tests, and the agent image does not
- files the grader must see are declared in root-level `artifacts`
  ([artifacts](https://docs.harborframework.com/tasks/artifacts))
- `harbor run -p <path> -a oracle` runs the reference solution;
  `harbor run --repo <org/repo> -p <path>` runs a task from git;
  `harbor lint <path>` checks the package without a sandbox

`pyproject.toml` still has no runtime dependencies. ADR 0003 forbids adding
numpy, scipy, Qiskit, or Cirq until `spec/` or a later ADR requires them.

## Decision

Extend every `tasks/<task_id>/` with `tests/test.sh` and `tests/Dockerfile`.
Keep the ADR 0002 files. `task.toml` is a Harbor schema 1.4 document:

- `[metadata]` holds `id`, `family`, `difficulty`, `spec_reference`, `author`,
  `status`, and `[metadata.timeouts]` `solve_sec` / `test_sec` (positive
  integers, seconds). `difficulty` stays an author label. This ADR does not
  define the scale.
- `[task].name` is `qcbench/<task_id>`. `[agent].timeout_sec` equals
  `solve_sec`. `[verifier].timeout_sec` equals `test_sec`.
- `[verifier].environment_mode` is `separate`. `[verifier.environment]` sets
  `network_mode = "no-network"` and `workdir = "/task"`, so the grader starts
  offline. pytest is installed when the verifier image is built.
- `[environment].workdir` is `/task`. `build_timeout_sec` is a positive number
  of seconds. The agent baseline stays Harbor's default `public` network so
  agent setup can download tools.
- `artifacts` includes `/task/output`. That is the container path of the
  `output/` directory ADR 0002 already uses. It is a harness path, not a
  physics convention.

Both Dockerfiles start `FROM` the pinned `python:3.12.12-slim-bookworm` image
and copy `uv` from `ghcr.io/astral-sh/uv:0.9.7` (the tag in Harbor's pytest
verifier template). The verifier image installs `pytest==9.2.0`, the pin in
`pyproject.toml`. The agent Dockerfile must not `COPY` or `ADD` `tests/` or
`solution/`.

`tests/test.sh` runs pytest and writes `1` or `0` to `/logs/verifier/reward.txt`.
The script exits 0 after either score so Harbor records the reward. The local
gate sets `QCBENCH_PYTHON`, `QCBENCH_TESTS_FILE`, and `QCBENCH_REWARD_DIR`.

`make validate` still runs the reference solution and a do-nothing copy. The
pass rule is reward `1` after the solution and reward `0` without it. A
verifier that scores `1` on an empty directory is rejected.

`example_000_smoke` stays a harness check: the solution writes
`output/smoke.txt`. It is not a science task.

## Consequences

`harbor run -p tasks/example_000_smoke -a oracle` is the Docker acceptance
command. `make validate` does not build images. Science tasks still cannot
record a real pass criterion until the owner fills `spec/`.
