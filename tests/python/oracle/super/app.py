import logging
import threading


class T(threading.Thread):
    def __init__(self) -> None:
        super().__init__()


class F(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return super().format(record)
