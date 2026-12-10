"""Diagnostics and exception types shared by every compiler stage."""
from dataclasses import dataclass
from typing import Any


@dataclass
class Diagnostic:
    code: str          # E1xx lexical, E2xx syntax, E3xx semantic, E4xx runtime, W1xx warnings
    severity: str      # "error" | "warning"
    message: str
    line: int
    col: int
    stage: str         # lexer | parser | semantic | runtime

    def to_dict(self) -> dict:
        return {"code": self.code, "severity": self.severity, "message": self.message,
                "line": self.line, "col": self.col, "stage": self.stage}


def error(code, message, line, col, stage) -> Diagnostic:
    return Diagnostic(code, "error", message, line, col, stage)


def warning(code, message, line, col, stage="semantic") -> Diagnostic:
    return Diagnostic(code, "warning", message, line, col, stage)


class MiniRuntimeError(Exception):
    """Raised by the runtime. `fatal` errors (resource limits) cannot be caught by try/catch."""

    def __init__(self, code: str, message: str, line: int = 0, col: int = 0, fatal: bool = False):
        super().__init__(message)
        self.code, self.message, self.line, self.col, self.fatal = code, message, line, col, fatal

    def to_diagnostic(self) -> Diagnostic:
        return Diagnostic(self.code, "error", self.message, self.line, self.col, "runtime")


class MiniThrow(Exception):
    """A value raised by the MiniLang `throw` statement."""

    def __init__(self, value: Any, line: int = 0, col: int = 0):
        super().__init__("throw")
        self.value, self.line, self.col = value, line, col
