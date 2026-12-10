from compiler import runtime as R
from compiler.pipeline import compile_source, execute


def run(src, engine="vm", optimize=False, limits=None):
    """Compile + run; returns (output, error_diagnostic_or_None, compile_result)."""
    res = compile_source(src, optimize)
    assert res.ok, [d.message for d in res.diagnostics]
    info = execute(res, engine, optimize, limits)
    return info["output"], info["error"], res


def all_engines(src, limits=None):
    """Run on interpreter, VM, optimized VM. Returns list of (output, error_code)."""
    out = []
    for engine, opt in (("interpreter", False), ("vm", False), ("vm", True)):
        o, e, _ = run(src, engine, opt, limits)
        out.append((o, e.code if e else None))
    return out


def codes(src):
    res = compile_source(src, False)
    return [d.code for d in res.diagnostics]
