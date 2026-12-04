# qcircuit-bench

Execution-graded agent benchmark for quantum circuit design. An agent under
test writes circuit code. A simulator grades it. Scientific definitions are
owner-written in [`spec/`](spec/). Package name: `qcbench`.

## Status

| Item | State |
| --- | --- |
| M0 scaffold | merged |
| Harbor task package | in review |
| `spec/` | headings only, `TODO(owner)` |
| Tasks | `example_000_smoke` harness check |

Milestone detail is in [`PROGRESS.md`](PROGRESS.md).

## Quickstart

Install [uv](https://docs.astral.sh/uv/) and Python 3.12, then:

```bash
make setup && make check
```

## Add a task

```bash
uv run python tools/new_task.py <family>_<nnn>_<slug>
```

Write the task from `spec/`. Do not edit `spec/` or `data/gold/`.
`example_000_smoke` shows the directory shape. It is not a science task.

## Terminal-Bench (Harbor)

Tasks are Harbor task directories, schema 1.4. The format is documented at
[Harbor tasks](https://docs.harborframework.com/tasks/overview). Each task has
`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`,
and `tests/test.sh`. `tests/test.sh` runs pytest and writes a reward of `1` or
`0` to `/logs/verifier/reward.txt`. The agent image does not contain `tests/`.
Harbor's separate verifier image does, and it receives `/task/output` as an
artifact. qcbench fields (`id`, `family`, `spec_reference`, `status`,
timeouts in seconds) live under `[metadata]`.

`example_000_smoke` only checks that the harness can score a file the solution
writes. It has no circuit, fidelity, or physical claim. The image is Python
3.12 plus `uv`. `pytest==9.2.0` is installed in the verifier image, matching
`pyproject.toml`. numpy, scipy, Qiskit, and Cirq are not installed: `spec/`
does not name them yet (`docs/adr/0003-tooling.md`).

From a checkout, with Docker and Harbor installed:

```bash
harbor run -p tasks/example_000_smoke -a oracle
harbor run -p tasks -a oracle
harbor lint tasks/example_000_smoke
```

From the git repository, without a local checkout of the task tree:

```bash
harbor run --repo YueDongSun/qcircuit-bench -p tasks/example_000_smoke -a oracle
```

`harbor run -a oracle` executes `solution/solve.sh` and then the verifier.
`make validate` runs that reward script locally and does not build the image.

## Add a real task later

1. The owner fills the `spec/` section the task will cite. Agents do not edit `spec/`.
2. Scaffold a draft: `uv run python tools/new_task.py <family>_<nnn>_<slug>`.
3. Replace `instruction.md`, `solution/solve.sh`, and `tests/test_outputs.py`
   from that section. Keep `tests/test.sh` as the reward entrypoint.
4. Cite a tolerance by name from `spec/TOLERANCES.md` once the owner has written
   one. Do not invent a number.
5. Leave `status = "draft"` while the cited section is still `TODO(owner)`.
6. `make validate` must pass: reward `1` after the solution, reward `0` without it.

## Contracts

- [AGENTS.md](AGENTS.md) for agents and reviewers
- [CONTRIBUTING.md](CONTRIBUTING.md) for branches, commits, and reviews
- [spec/](spec/) for the science the owner still has to fill
