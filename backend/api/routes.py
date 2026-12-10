"""REST API. Heavy work runs in a sandboxed worker thread with hard limits."""
import sqlite3
from typing import List

from fastapi import APIRouter, HTTPException

from compiler import runtime as R
from compiler.lexer import tokenize
from compiler.pipeline import compile_response, compile_source, run_pipeline, run_sandboxed

from . import storage
from .samples import SAMPLES
from .schemas import (CompileRequest, DebugRequest, ProgramIn, ProgramOut, ProgramSummary,
                      RunRequest, SourceRequest)

router = APIRouter()


def _limits() -> R.Limits:
    return R.Limits()


def _sandbox(fn):
    try:
        return run_sandboxed(fn, timeout=_limits().max_time + 5)
    except TimeoutError:
        raise HTTPException(status_code=408, detail="Execution exceeded the hard time limit")


@router.get("/health")
def health():
    return {"status": "ok", "language": "MiniLang", "version": "1.0.0"}


@router.get("/limits")
def limits():
    l = _limits()
    return {"max_steps": l.max_steps, "max_time_seconds": l.max_time, "max_call_depth": l.max_call_depth,
            "max_output_chars": l.max_output_chars, "max_collection_size": l.max_collection_size}


@router.post("/tokenize")
def tokenize_ep(req: SourceRequest):
    tokens, diags = tokenize(req.source)
    return {"tokens": [t.to_dict() for t in tokens], "diagnostics": [d.to_dict() for d in diags]}


@router.post("/compile")
def compile_ep(req: CompileRequest):
    return _sandbox(lambda: compile_response(compile_source(req.source, req.optimize), True))


@router.post("/run")
def run_ep(req: RunRequest):
    return _sandbox(lambda: run_pipeline(req.source, req.engine, req.optimize, False, _limits(), req.artifacts))


@router.post("/debug")
def debug_ep(req: DebugRequest):
    """Runs on the VM with tracing: returns one snapshot per executed instruction."""
    return _sandbox(lambda: run_pipeline(req.source, "vm", req.optimize, True, _limits(), True, req.trace_limit))


@router.get("/samples")
def samples():
    return SAMPLES


@router.get("/programs", response_model=List[ProgramSummary])
def list_programs():
    return storage.list_programs()


@router.post("/programs", response_model=ProgramOut, status_code=201)
def save_program(body: ProgramIn):
    return storage.save_program(body.name, body.source)


@router.get("/programs/{pid}", response_model=ProgramOut)
def get_program(pid: int):
    p = storage.get_program(pid)
    if not p:
        raise HTTPException(status_code=404, detail="Program not found")
    return p


@router.put("/programs/{pid}", response_model=ProgramOut)
def update_program(pid: int, body: ProgramIn):
    try:
        p = storage.update_program(pid, body.name, body.source)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Another program already uses that name")
    if not p:
        raise HTTPException(status_code=404, detail="Program not found")
    return p


@router.delete("/programs/{pid}", status_code=204)
def delete_program(pid: int):
    if not storage.delete_program(pid):
        raise HTTPException(status_code=404, detail="Program not found")
