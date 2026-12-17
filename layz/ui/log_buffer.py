import logging
from collections import deque


class LogBuffer(logging.Handler):
    """Keeps the latest log lines in memory so the UI can show them."""

    def __init__(self, max_lines: int) -> None:
        super().__init__()
        self._lines: deque[str] = deque(maxlen=max_lines)

    def emit(self, record: logging.LogRecord) -> None:
        self._lines.append(self.format(record))

    def lines(self) -> list[str]:
        with self.lock:
            return list(self._lines)
