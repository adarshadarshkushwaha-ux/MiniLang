"""Pydantic request/response models (input validation for every endpoint)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

MAX_SOURCE_CHARS = 50_000


class SourceRequest(BaseModel):
    source: str = Field(default="", max_length=MAX_SOURCE_CHARS)


class CompileRequest(SourceRequest):
    optimize: bool = True


class RunRequest(CompileRequest):
    engine: Literal["vm", "interpreter"] = "vm"
    artifacts: bool = True


class DebugRequest(CompileRequest):
    trace_limit: int = Field(default=3000, ge=1, le=5000)


class ProgramIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    source: str = Field(default="", max_length=MAX_SOURCE_CHARS)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = v.strip()
        if not v or any(c in v for c in '/\\<>"'):
            raise ValueError("name must be non-empty and must not contain / \\ < > or quotes")
        return v


class ProgramOut(BaseModel):
    id: int
    name: str
    source: str
    updated_at: str


class ProgramSummary(BaseModel):
    id: int
    name: str
    updated_at: str
