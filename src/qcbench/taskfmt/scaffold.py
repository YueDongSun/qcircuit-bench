"""Scaffold a draft task directory.

The generated verifier checks a sentinel file. That sentinel is a format
placeholder, not a physical result. See ``docs/adr/0002-task-format.md`` and
``docs/adr/0004-harbor-task-package.md``. Timeouts written into ``task.toml``
are seconds.
"""

import stat
from pathlib import Path

from qcbench.taskfmt.harbor import (
    TaskTomlInput,
    agent_dockerfile,
    task_toml,
    verifier_dockerfile,
    verifier_script,
)
from qcbench.taskfmt.ids import TASK_ID_RE
from qcbench.taskfmt.validate import TaskFormatError

SOLVE_SEC = 60
TEST_SEC = 60
_SPEC_REFERENCE = "spec/TASKS.md#task-families"


def dockerfile_text() -> str:
    """Return the pinned agent Dockerfile. See docs/adr/0004-harbor-task-package.md."""
    return agent_dockerfile()


def scaffold_task(task_id: str, *, tasks_root: Path) -> Path:
    """Create ``tasks_root/task_id`` and return that path.

    Raises ``TaskFormatError`` when the id is illegal or the directory exists.
    """
    match = TASK_ID_RE.fullmatch(task_id)
    if match is None:
        raise TaskFormatError(f"task id must match <family>_<nnn>_<slug>, got {task_id!r}")
    family = match.group("family")
    destination = tasks_root / task_id
    if destination.exists():
        raise TaskFormatError(f"task already exists: {destination}")
    (destination / "environment").mkdir(parents=True)
    (destination / "solution").mkdir()
    (destination / "tests").mkdir()
    (destination / "task.toml").write_text(
        task_toml(
            TaskTomlInput(
                task_id=task_id,
                family=family,
                difficulty="unspecified",
                spec_reference=_SPEC_REFERENCE,
                author="scaffold",
                status="draft",
                description="Format scaffold. Not a science task.",
                keywords=("scaffold",),
                solve_sec=SOLVE_SEC,
                test_sec=TEST_SEC,
            )
        ),
        encoding="utf-8",
    )
    (destination / "instruction.md").write_text(
        _instruction(task_id),
        encoding="utf-8",
    )
    (destination / "environment" / "Dockerfile").write_text(
        dockerfile_text(),
        encoding="utf-8",
    )
    (destination / "tests" / "Dockerfile").write_text(
        verifier_dockerfile(),
        encoding="utf-8",
    )
    solve = destination / "solution" / "solve.sh"
    solve.write_text(_solve(task_id), encoding="utf-8")
    solve.chmod(solve.stat().st_mode | stat.S_IEXEC)
    script = destination / "tests" / "test.sh"
    script.write_text(verifier_script(), encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    (destination / "tests" / "test_outputs.py").write_text(
        _test_outputs(task_id),
        encoding="utf-8",
    )
    return destination


def _instruction(task_id: str) -> str:
    return (
        f"# {task_id}\n"
        "\n"
        "Format scaffold, not a science task. Do not invent a physical\n"
        "quantity. Replace this file from `spec/` before review.\n"
        "\n"
        "Write `output/sentinel.txt` containing exactly this line:\n"
        "\n"
        "```text\n"
        f"{task_id}\n"
        "```\n"
    )


def _solve(task_id: str) -> str:
    return (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "mkdir -p output\n"
        f"printf '%s\\n' '{task_id}' > output/sentinel.txt\n"
    )


def _test_outputs(task_id: str) -> str:
    return (
        '"""Format placeholder verifier.\n'
        "\n"
        "Not a physical check. Named tolerances belong in spec/TOLERANCES.md.\n"
        "See docs/adr/0002-task-format.md.\n"
        '"""\n'
        "\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def test_sentinel() -> None:\n"
        '    text = Path("output/sentinel.txt").read_text(encoding="utf-8")\n'
        f'    assert text == "{task_id}\\n"\n'
    )
