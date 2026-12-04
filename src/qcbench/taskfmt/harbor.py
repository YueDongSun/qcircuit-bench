"""Harbor task package (schema 1.4).

Timeouts are seconds. The verifier reward is the dimensionless Harbor score
``1`` or ``0``, written to ``/logs/verifier/reward.txt``. This module does not
define a physical quantity. See ``docs/adr/0004-harbor-task-package.md``.

The image tag for ``uv`` matches the pytest verifier template shipped by
``harbor task init`` (``ghcr.io/astral-sh/uv:0.9.7``). ``pytest`` is pinned to
the same version as ``pyproject.toml``, not the older pin in that template.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

from qcbench.taskfmt.errors import TaskFormatError

# Index digest for python:3.12.12-slim-bookworm, read from Docker Hub on 2026-11-12.
BASE_IMAGE = (
    "python:3.12.12-slim-bookworm"
    "@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c"
)
UV_IMAGE = "ghcr.io/astral-sh/uv:0.9.7"
PYTEST_SPEC = "pytest==9.2.0"

HARBOR_SCHEMA_VERSION = "1.4"
PACKAGE_ORG = "qcbench"
WORKDIR = "/task"
OUTPUT_ARTIFACT = "/task/output"
REWARD_FILE = "/logs/verifier/reward.txt"
REWARD_PASS = "1"
REWARD_FAIL = "0"
BUILD_TIMEOUT_SEC = 600
VERIFIER_ENVIRONMENT_MODE = "separate"
VERIFIER_NETWORK_MODE = "no-network"

_IMAGE_REF_RE = re.compile(r"^(?:FROM\s+|COPY\s+--from=)(\S+)", re.MULTILINE)
_LEAK_RE = re.compile(r"(?i)^\s*(?:COPY|ADD)\b.*\b(?:tests|solution)/", re.MULTILINE)
_ROOT_KEYS = frozenset(
    {
        "schema_version",
        "artifacts",
        "task",
        "metadata",
        "verifier",
        "agent",
        "environment",
        "solution",
        "source",
        "steps",
        "multi_step_reward_strategy",
    }
)


def agent_dockerfile() -> str:
    """Return the agent image. It does not install the verifier or copy tests."""
    return (
        "# Agent image. Python 3.12 matches .python-version.\n"
        "# pyproject.toml has no runtime dependencies, so this image does not\n"
        "# install numpy, scipy, Qiskit, or Cirq. See docs/adr/0003-tooling.md\n"
        "# and docs/adr/0004-harbor-task-package.md.\n"
        f"FROM {BASE_IMAGE}\n"
        "\n"
        f"COPY --from={UV_IMAGE} /uv /usr/local/bin/uv\n"
        "\n"
        f"WORKDIR {WORKDIR}\n"
    )


def verifier_dockerfile() -> str:
    """Return the separate verifier image. Its build context is ``tests/``."""
    return (
        "# Separate Harbor verifier. Build context is tests/.\n"
        f"# Installs {PYTEST_SPEC}, the same pin as pyproject.toml.\n"
        "# See docs/adr/0004-harbor-task-package.md.\n"
        f"FROM {BASE_IMAGE}\n"
        "\n"
        f"COPY --from={UV_IMAGE} /uv /usr/local/bin/uv\n"
        "\n"
        f"RUN uv pip install --system {PYTEST_SPEC}\n"
        "\n"
        f"WORKDIR {WORKDIR}\n"
        "\n"
        "COPY . /tests/\n"
    )


def verifier_script() -> str:
    """Return ``tests/test.sh``. Harbor reads ``/logs/verifier/reward.txt``."""
    return "\n".join(
        (
            "#!/usr/bin/env bash",
            "# Harbor verifier entrypoint. Scores are the dimensionless values 1 and 0.",
            f"# Harbor reads {REWARD_FILE}.",
            "# See docs/adr/0004-harbor-task-package.md.",
            "# QCBENCH_PYTHON, QCBENCH_TESTS_FILE, and QCBENCH_REWARD_DIR override",
            "# the Harbor paths when the local validate gate runs this script.",
            "set -euo pipefail",
            "",
            'py="${QCBENCH_PYTHON:-python}"',
            'tests_file="${QCBENCH_TESTS_FILE:-/tests/test_outputs.py}"',
            'reward_dir="${QCBENCH_REWARD_DIR:-/logs/verifier}"',
            'mkdir -p "$reward_dir"',
            "",
            ('if "$py" -m pytest "$tests_file" --strict-markers -p no:cacheprovider -q; then'),
            "  printf '1\\n' > \"$reward_dir/reward.txt\"",
            "else",
            "  printf '0\\n' > \"$reward_dir/reward.txt\"",
            "fi",
            "",
        )
    )


@dataclass(frozen=True)
class TaskTomlInput:
    """Fields written into one Harbor ``task.toml``. Timeouts are seconds."""

    task_id: str
    family: str
    difficulty: str
    spec_reference: str
    author: str
    status: str
    description: str
    keywords: tuple[str, ...]
    solve_sec: int
    test_sec: int


def task_toml(spec: TaskTomlInput) -> str:
    """Return a Harbor ``task.toml`` whose ``[metadata]`` holds the qcbench fields."""
    keyword_text = ", ".join(f'"{word}"' for word in spec.keywords)
    task_id = spec.task_id
    author = spec.author
    description = spec.description
    solve_sec = spec.solve_sec
    test_sec = spec.test_sec
    return (
        "# Harbor task package, schema 1.4. See docs/adr/0004-harbor-task-package.md.\n"
        f'schema_version = "{HARBOR_SCHEMA_VERSION}"\n'
        f'artifacts = ["{OUTPUT_ARTIFACT}"]\n'
        "\n"
        "[task]\n"
        f'name = "{PACKAGE_ORG}/{task_id}"\n'
        f'description = "{description}"\n'
        f'authors = [{{ name = "{author}" }}]\n'
        f"keywords = [{keyword_text}]\n"
        "\n"
        "[metadata]\n"
        f'id = "{task_id}"\n'
        f'family = "{spec.family}"\n'
        f'difficulty = "{spec.difficulty}"\n'
        f'spec_reference = "{spec.spec_reference}"\n'
        f'author = "{author}"\n'
        f'status = "{spec.status}"\n'
        "\n"
        "[metadata.timeouts]\n"
        f"solve_sec = {solve_sec}\n"
        f"test_sec = {test_sec}\n"
        "\n"
        "[verifier]\n"
        f"timeout_sec = {test_sec}.0\n"
        f'environment_mode = "{VERIFIER_ENVIRONMENT_MODE}"\n'
        "\n"
        "[verifier.environment]\n"
        f'network_mode = "{VERIFIER_NETWORK_MODE}"\n'
        f'workdir = "{WORKDIR}"\n'
        "\n"
        "[agent]\n"
        f"timeout_sec = {solve_sec}.0\n"
        "\n"
        "[environment]\n"
        f"build_timeout_sec = {BUILD_TIMEOUT_SEC}.0\n"
        f'workdir = "{WORKDIR}"\n'
    )


def require_harbor_package(
    table: dict[str, object],
    *,
    task_id: str,
    author: str,
    solve_sec: int,
    test_sec: int,
) -> None:
    """Check Harbor sections. ``task_id`` and ``author`` come from ``[metadata]``."""
    unknown = sorted(set(table) - _ROOT_KEYS)
    if unknown:
        _fail(f"{task_id} task.toml has unknown root keys: {', '.join(unknown)}")
    schema = table.get("schema_version")
    if schema != HARBOR_SCHEMA_VERSION:
        _fail(f"{task_id} schema_version must be {HARBOR_SCHEMA_VERSION}, got {schema!r}")
    _require_artifacts(table.get("artifacts"), task_id)
    _require_task_section(table.get("task"), task_id=task_id, author=author)
    _require_phase_timeouts(
        table,
        task_id=task_id,
        solve_sec=solve_sec,
        test_sec=test_sec,
    )
    _require_workdir(table.get("environment"), f"{task_id} environment", task_id)
    environment = _as_dict(table.get("environment"), f"{task_id} environment")
    _require_positive_number(
        environment.get("build_timeout_sec"),
        f"{task_id} build_timeout_sec",
    )


def require_dockerfiles(task_dir: Path) -> None:
    """Check the agent and verifier Dockerfiles. Tags must include a version."""
    agent = (task_dir / "environment" / "Dockerfile").read_text(encoding="utf-8")
    verifier = (task_dir / "tests" / "Dockerfile").read_text(encoding="utf-8")
    _require_image_refs(agent, task_dir.name)
    _require_image_refs(verifier, task_dir.name)
    for text, label in ((agent, "environment/Dockerfile"), (verifier, "tests/Dockerfile")):
        if BASE_IMAGE not in text or UV_IMAGE not in text:
            _fail(f"{task_dir.name} {label} must use the pinned Python and uv images")
    if _LEAK_RE.search(agent):
        _fail(f"{task_dir.name} environment/Dockerfile copies tests or solution into the image")
    if PYTEST_SPEC not in verifier or "COPY . /tests/" not in verifier:
        _fail(f"{task_dir.name} tests/Dockerfile must install {PYTEST_SPEC} and COPY . /tests/")


def require_verifier_script(task_dir: Path) -> None:
    """Require the Harbor reward path and a pytest invocation in ``tests/test.sh``."""
    text = (task_dir / "tests" / "test.sh").read_text(encoding="utf-8")
    if REWARD_FILE not in text or "pytest" not in text or "test_outputs.py" not in text:
        _fail(f"{task_dir.name} tests/test.sh must run pytest and write {REWARD_FILE}")


def _require_artifacts(value: object, task_id: str) -> None:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        _fail(f"{task_id} artifacts must be a list of strings")
    if OUTPUT_ARTIFACT not in value:
        _fail(f"{task_id} artifacts must include {OUTPUT_ARTIFACT}")


def _require_task_section(value: object, *, task_id: str, author: str) -> None:
    section = _as_dict(value, f"{task_id} task")
    name = _require_text(section.get("name"), f"{task_id} task.name")
    if name != f"{PACKAGE_ORG}/{task_id}":
        _fail(f"{task_id} task.name must be {PACKAGE_ORG}/{task_id}")
    _require_text(section.get("description"), f"{task_id} task.description")
    authors = section.get("authors")
    if not isinstance(authors, list) or not authors:
        _fail(f"{task_id} task.authors must list at least one author")
    names = [
        _require_text(_as_dict(item, f"{task_id} author").get("name"), f"{task_id} author name")
        for item in authors
    ]
    if author not in names:
        _fail(f"{task_id} task.authors must include {author}")


def _require_phase_timeouts(
    table: dict[str, object],
    *,
    task_id: str,
    solve_sec: int,
    test_sec: int,
) -> None:
    verifier = _as_dict(table.get("verifier"), f"{task_id} verifier")
    agent = _as_dict(table.get("agent"), f"{task_id} agent")
    _require_equal_seconds(verifier.get("timeout_sec"), test_sec, f"{task_id} verifier.timeout_sec")
    _require_equal_seconds(agent.get("timeout_sec"), solve_sec, f"{task_id} agent.timeout_sec")
    if verifier.get("environment_mode") != VERIFIER_ENVIRONMENT_MODE:
        _fail(f"{task_id} verifier.environment_mode must be {VERIFIER_ENVIRONMENT_MODE}")
    sandbox = _as_dict(verifier.get("environment"), f"{task_id} verifier.environment")
    if sandbox.get("network_mode") != VERIFIER_NETWORK_MODE:
        _fail(f"{task_id} verifier network_mode must be {VERIFIER_NETWORK_MODE}")
    _require_workdir(sandbox, f"{task_id} verifier.environment", task_id)


def _require_workdir(value: object, label: str, task_id: str) -> None:
    section = _as_dict(value, label)
    if section.get("workdir") != WORKDIR:
        _fail(f"{task_id} {label} workdir must be {WORKDIR}")


def _require_image_refs(text: str, task_name: str) -> None:
    images = _IMAGE_REF_RE.findall(text)
    has_from = any(line.startswith("FROM ") for line in text.splitlines())
    if not images or not has_from:
        _fail(f"{task_name} Dockerfile has no FROM image")
    for image in images:
        _require_version_tag(image, task_name)


def _require_version_tag(image: str, task_name: str) -> None:
    if ":" not in image:
        _fail(f"{task_name} base image must include a version tag")
    tag = image.split(":", 1)[1].split("@", 1)[0]
    if tag in {"latest", "stable"} or re.search(r"\d", tag) is None:
        _fail(f"{task_name} base image tag must include a version")


def _require_equal_seconds(value: object, expected: int, label: str) -> None:
    if isinstance(value, bool):
        _fail(f"{label} must equal {expected} seconds")
    if isinstance(value, int) and value == expected:
        return
    if isinstance(value, float) and value == float(expected):
        return
    _fail(f"{label} must equal {expected} seconds")


def _require_positive_number(value: object, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int | float) or value <= 0:
        _fail(f"{label} must be a positive number")


def _require_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(f"{label} must be a non-empty string")
    return value


def _as_dict(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        _fail(f"{label} must be a table")
    mapped: dict[str, object] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            _fail(f"{label} keys must be strings")
        mapped[key] = item
    return mapped


def _fail(message: str) -> NoReturn:
    raise TaskFormatError(message)
