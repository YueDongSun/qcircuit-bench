"""Task-format errors.

See ``docs/adr/0002-task-format.md`` and ``docs/adr/0004-harbor-task-package.md``.
"""


class TaskFormatError(Exception):
    """A task id or task directory breaks the format contract."""
