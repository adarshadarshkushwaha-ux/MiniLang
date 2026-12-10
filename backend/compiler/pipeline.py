"""Orchestrates every compiler stage. Each stage is an independent module; this file only wires them."""
import sys
import threading
import time
from typing import Optional

from . import runtime as R
from .ast_nodes import ast_to_dict
from .errors import Diagnostic, MiniRuntimeError, MiniThrow, error
from .interpreter import Interpreter
from .ir_generator import generate_ir
from .lexer import tokenize
from .optimizer import optimize
from .parser import parse
from .semantic import analyze
from .virtual_machine import VirtualMachine, disassemble, link

sys.setrecursionlimit(max(sys.getrecursionlimit(), 30000))
MAX_SOURCE_CHARS = 50_000


class CompileResult:
    def __init__(self):
        self.tokens = []
        self.program = None
        self.symbols = None
        self.ir = None
        self.ir_opt = None
        self.opt_stats = None
        self.diagnostics: list = []
        self.timings: dict = {}
        self.failed_stage: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.failed_stage is None


def compile_source(source: str, do_optimize: bool = True) -> CompileResult:
    res = CompileResult()

    def timed(name, fn):
        t0 = time.perf_counter()
        out = fn()
        res.timings[name] = round((time.perf_counter() - t0) * 1000, 3)
        return out

    try:
        res.tokens, d = timed("lexer", lambda: tokenize(source))
        res.diagnostics += d
        if d:
            res.failed_stage = "lexer"; return res
        res.program, d = timed("parser", lambda: parse(res.tokens))
        res.diagnostics += d
        if d:
            res.failed_stage = "parser"; return res
        d, res.symbols = timed("semantic", lambda: analyze(res.program))
        res.diagnostics += d
        if any(x.severity == "error" for x in d):
            res.failed_stage = "semantic"; return res
        res.ir = timed("ir", lambda: generate_ir(res.program))
        if do_optimize:
            res.ir_opt, res.opt_stats = timed("optimizer", lambda: optimize(res.ir))
    except RecursionError:
        res.diagnostics.append(error("E207", "Program is nested too deeply to compile", 1, 1, "parser"))
        res.failed_stage = "parser"
    return res


def execute(res: CompileResult, engine: str = "vm", do_optimize: bool = True,
            limits: Optional[R.Limits] = None, trace: bool = False, trace_limit: int = 3000) -> dict:
    """Run a successfully compiled program. Returns a plain dict."""
    ctx = R.Context(limits)
    info = {"engine": engine, "output": "", "steps": 0, "time_ms": 0.0, "error": None,
            "variables": [], "trace": None, "trace_truncated": False}
    ir = res.ir_opt if (do_optimize and res.ir_opt is not None) else res.ir
    engine_obj = None
    try:
        if engine == "interpreter":
            engine_obj = Interpreter(res.program, ctx)
        else:
            engine_obj = VirtualMachine(ir, ctx, trace=trace, trace_limit=trace_limit)
        engine_obj.run()
    except MiniThrow as t:
        info["error"] = error("E409", f"Uncaught exception: {R.format_value(t.value, True)}", t.line, t.col, "runtime")
    except MiniRuntimeError as e:
        info["error"] = e.to_diagnostic()
    except RecursionError:
        info["error"] = error("E405", "Stack overflow", 0, 0, "runtime")
    info["output"] = ctx.output
    info["steps"] = ctx.steps
    info["time_ms"] = ctx.elapsed_ms
    if engine_obj is not None:
        gl = engine_obj.globals.vars if engine == "interpreter" else engine_obj.globals
        info["variables"] = R.snapshot(gl)
        if trace and engine != "interpreter":
            info["trace"] = engine_obj.trace
            info["trace_truncated"] = engine_obj.trace_truncated
    return info


def run_pipeline(source: str, engine: str = "vm", do_optimize: bool = True, trace: bool = False,
                 limits: Optional[R.Limits] = None, artifacts: bool = True, trace_limit: int = 3000) -> dict:
    """Compile + execute and build the JSON-serialisable response used by the API."""
    res = compile_source(source, do_optimize)
    out = compile_response(res, artifacts)
    out["execution"] = None
    if res.ok:
        out["execution"] = execute(res, engine, do_optimize, limits, trace, trace_limit)
        if out["execution"]["error"] is not None:
            e = out["execution"]["error"]
            out["diagnostics"].append(e.to_dict())
            out["execution"]["error"] = e.to_dict()
    out["success"] = res.ok and out["execution"]["error"] is None
    return out


def compile_response(res: CompileResult, artifacts: bool = True) -> dict:
    out = {"success": res.ok, "failed_stage": res.failed_stage,
           "diagnostics": [d.to_dict() for d in res.diagnostics], "timings": res.timings}
    if artifacts:
        out["tokens"] = [t.to_dict() for t in res.tokens]
        out["ast"] = ast_to_dict(res.program) if res.program is not None and res.failed_stage in (None, "semantic") else None
        out["symbols"] = res.symbols.dump() if res.symbols is not None else []
        out["ir"] = res.ir.to_listing() if res.ir is not None else []
        out["ir_optimized"] = res.ir_opt.to_listing() if res.ir_opt is not None else []
        out["optimization"] = res.opt_stats
        out["bytecode"] = disassemble(link(res.ir_opt or res.ir)) if res.ir is not None else []
    return out


# -- sandbox helper --------------------------------------------------------------------
_stack_lock = threading.Lock()


def run_sandboxed(fn, timeout: float = 10.0, stack_mb: int = 64):
    """Run `fn` in a dedicated big-stack thread with a hard wall-clock backstop.
    (Cooperative limits inside the engines normally stop programs long before this fires.)"""
    box = {}

    def target():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - propagate to caller
            box["error"] = exc

    with _stack_lock:
        old = threading.stack_size()
        threading.stack_size(stack_mb * 1024 * 1024)
        try:
            t = threading.Thread(target=target, daemon=True)
            t.start()
        finally:
            threading.stack_size(old)
    t.join(timeout)
    if t.is_alive():
        raise TimeoutError("Execution exceeded the hard time limit")
    if "error" in box:
        raise box["error"]
    return box["value"]
