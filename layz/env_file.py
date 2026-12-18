"""Reads and updates the KEY=VALUE lines of a .env file, keeping its comments and order."""

import os
from collections.abc import Mapping
from pathlib import Path

# The file holds the bot token, so a new one is readable by its owner only.
NEW_FILE_MODE = 0o600


def read_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_line(line)
        if parsed:
            key, value = parsed
            values[key] = value
    return values


def write_env_file(path: Path, values: Mapping[str, str]) -> None:
    """Sets each key in place, or appends it when the file does not have it yet."""
    for key, value in values.items():
        if "\n" in value or "\r" in value:
            raise ValueError(f"{key} must fit on one line.")

    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(values)
    for index, line in enumerate(lines):
        parsed = _parse_line(line)
        if parsed and parsed[0] in remaining:
            key = parsed[0]
            lines[index] = f"{key}={remaining.pop(key)}"
    lines += [f"{key}={value}" for key, value in remaining.items()]

    file_descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, NEW_FILE_MODE)
    with os.fdopen(file_descriptor, "w", encoding="utf-8") as env_file:
        env_file.write("\n".join(lines) + "\n")


def _parse_line(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return key.strip(), value
