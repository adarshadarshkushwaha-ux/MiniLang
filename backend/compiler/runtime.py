"""Runtime support shared by the tree-walking interpreter and the bytecode VM:
value semantics, operators, built-in functions, resource limits."""
import math
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, NamedTuple, Optional

from .errors import MiniRuntimeError

INT_MIN, INT_MAX = -(2 ** 63), 2 ** 63 - 1
NUM = frozenset({"int", "float"})
_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?\d+(\.\d+)?$")


@dataclass
class Limits:
    max_steps: int = 2_000_000
    max_time: float = 5.0
    max_call_depth: int = 1000
    max_output_chars: int = 100_000
    max_collection_size: int = 1_000_000


class Context:
    """Per-run state: step counter, wall-clock deadline, output buffer."""

    def __init__(self, limits: Optional[Limits] = None):
        self.limits = limits or Limits()
        self.lines: List[str] = []
        self.out_chars = 0
        self.steps = 0
        self.start = time.perf_counter()

    def tick(self, line=0, col=0):
        self.steps += 1
        if self.steps > self.limits.max_steps:
            raise MiniRuntimeError("E406", f"Step limit exceeded ({self.limits.max_steps:,} steps) - possible infinite loop", line, col, True)
        if self.steps & 1023 == 0 and time.perf_counter() - self.start > self.limits.max_time:
            raise MiniRuntimeError("E407", f"Time limit exceeded ({self.limits.max_time:g}s)", line, col, True)

    def write(self, text: str, line=0, col=0):
        self.out_chars += len(text) + 1
        if self.out_chars > self.limits.max_output_chars:
            raise MiniRuntimeError("E410", f"Output limit exceeded ({self.limits.max_output_chars:,} characters)", line, col, True)
        self.lines.append(text)

    @property
    def output(self) -> str:
        return "\n".join(self.lines) + ("\n" if self.lines else "")

    @property
    def elapsed_ms(self) -> float:
        return round((time.perf_counter() - self.start) * 1000, 3)


def rt_error(code, msg, line=0, col=0):
    return MiniRuntimeError(code, msg, line, col)


# -- value helpers ----------------------------------------------------------------
def type_name(v: Any) -> str:
    if v is None: return "null"
    t = type(v)
    if t is bool: return "bool"
    if t is int: return "int"
    if t is float: return "float"
    if t is str: return "string"
    if t is list: return "array"
    return "unknown"


def is_num(v) -> bool:
    return type(v) is int or type(v) is float


def format_value(v: Any, nested: bool = False, _seen: Optional[set] = None) -> str:
    t = type(v)
    if v is None: return "null"
    if t is bool: return "true" if v else "false"
    if t is int: return str(v)
    if t is float: return repr(v)
    if t is str:
        if not nested: return v
        esc = v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
        return f'"{esc}"'
    if t is list:
        _seen = _seen or set()
        if id(v) in _seen: return "[...]"
        _seen.add(id(v))
        out = "[" + ", ".join(format_value(x, True, _seen) for x in v) + "]"
        _seen.discard(id(v))
        return out
    return str(v)


def values_equal(a, b, depth=0) -> bool:
    if depth > 200:
        raise rt_error("E403", "Structure too deeply nested to compare")
    ta, tb = type(a), type(b)
    if is_num(a) and is_num(b): return a == b
    if ta is not tb: return False
    if ta is list:
        return len(a) == len(b) and all(values_equal(x, y, depth + 1) for x, y in zip(a, b))
    return a == b


def check_int(r: int, line, col) -> int:
    if r < INT_MIN or r > INT_MAX:
        raise rt_error("E408", "Integer overflow (64-bit signed range exceeded)", line, col)
    return r


def require_bool(v, what: str, line=0, col=0):
    if type(v) is not bool:
        if what in ("&&", "||"):
            raise rt_error("E403", f"Operands of '{what}' must be bool, got {type_name(v)}", line, col)
        raise rt_error("E403", f"Condition must be bool, got {type_name(v)}", line, col)
    return v


# -- operators ----------------------------------------------------------------------
def _type_err(op, a, b, line, col):
    return rt_error("E403", f"Cannot apply '{op}' to {type_name(a)} and {type_name(b)}", line, col)


def binary_op(op: str, a, b, line=0, col=0, limits: Optional[Limits] = None):
    if op == "==": return values_equal(a, b)
    if op == "!=": return not values_equal(a, b)
    if op == "+":
        if is_num(a) and is_num(b):
            r = a + b
            return check_int(r, line, col) if type(r) is int else r
        if type(a) is str and type(b) is str:
            if len(a) + len(b) > (limits.max_collection_size if limits else 1_000_000):
                raise MiniRuntimeError("E411", "String too long (memory limit)", line, col, True)
            return a + b
        raise _type_err(op, a, b, line, col)
    if op in ("-", "*"):
        if not (is_num(a) and is_num(b)): raise _type_err(op, a, b, line, col)
        r = a - b if op == "-" else a * b
        return check_int(r, line, col) if type(r) is int else r
    if op == "/":
        if not (is_num(a) and is_num(b)): raise _type_err(op, a, b, line, col)
        if b == 0: raise rt_error("E401", "Division by zero", line, col)
        return a / b
    if op == "%":
        if type(a) is not int or type(b) is not int: raise _type_err(op, a, b, line, col)
        if b == 0: raise rt_error("E401", "Modulo by zero", line, col)
        r = abs(a) % abs(b)
        return -r if a < 0 else r
    if op in ("<", "<=", ">", ">="):
        if (is_num(a) and is_num(b)) or (type(a) is str and type(b) is str):
            return a < b if op == "<" else a <= b if op == "<=" else a > b if op == ">" else a >= b
        raise _type_err(op, a, b, line, col)
    raise rt_error("E403", f"Unknown operator '{op}'", line, col)


def unary_op(op: str, a, line=0, col=0):
    if op == "-":
        if not is_num(a): raise rt_error("E403", f"Cannot apply unary '-' to {type_name(a)}", line, col)
        return check_int(-a, line, col) if type(a) is int else -a
    if op == "!":
        if type(a) is not bool: raise rt_error("E403", f"Cannot apply '!' to {type_name(a)}", line, col)
        return not a
    raise rt_error("E403", f"Unknown unary operator '{op}'", line, col)


def index_get(obj, idx, line=0, col=0):
    if type(obj) is not list and type(obj) is not str:
        raise rt_error("E403", f"Cannot index a value of type {type_name(obj)}", line, col)
    if type(idx) is not int:
        raise rt_error("E403", f"Index must be int, got {type_name(idx)}", line, col)
    if idx < 0 or idx >= len(obj):
        raise rt_error("E402", f"Index {idx} out of bounds for length {len(obj)}", line, col)
    return obj[idx]


def index_set(obj, idx, value, line=0, col=0):
    if type(obj) is str:
        raise rt_error("E403", "Strings are immutable; cannot assign to an index", line, col)
    if type(obj) is not list:
        raise rt_error("E403", f"Cannot index a value of type {type_name(obj)}", line, col)
    if type(idx) is not int:
        raise rt_error("E403", f"Index must be int, got {type_name(idx)}", line, col)
    if idx < 0 or idx >= len(obj):
        raise rt_error("E402", f"Index {idx} out of bounds for length {len(obj)}", line, col)
    obj[idx] = value


# -- built-in functions ---------------------------------------------------------------
class Sig(NamedTuple):
    min: int
    max: Optional[int]       # None = variadic
    ret: str
    params: tuple = ()       # allowed static types for leading params (frozenset) or None


_ANY = None
BUILTIN_SIGS: Dict[str, Sig] = {
    "print": Sig(0, None, "null"),
    "len": Sig(1, 1, "int", (frozenset({"string", "array"}),)),
    "push": Sig(2, 2, "null", (frozenset({"array"}), _ANY)),
    "pop": Sig(1, 1, "any", (frozenset({"array"}),)),
    "str": Sig(1, 1, "string"),
    "int": Sig(1, 1, "int"),
    "float": Sig(1, 1, "float"),
    "typeof": Sig(1, 1, "string"),
    "abs": Sig(1, 1, "any", (NUM,)),
    "sqrt": Sig(1, 1, "float", (NUM,)),
    "floor": Sig(1, 1, "int", (NUM,)),
    "min": Sig(2, None, "any"),
    "max": Sig(2, None, "any"),
}


def _need(args, name, line, col, *types):
    for i, ty in enumerate(types):
        if type_name(args[i]) not in ty:
            raise rt_error("E403", f"Argument {i + 1} of '{name}' must be {' or '.join(sorted(ty))}, got {type_name(args[i])}", line, col)


def call_builtin(name: str, args: list, ctx: Context, line=0, col=0):
    sig = BUILTIN_SIGS[name]
    if len(args) < sig.min or (sig.max is not None and len(args) > sig.max):
        raise rt_error("E403", f"'{name}' expects {sig.min} argument(s), got {len(args)}", line, col)
    if name == "print":
        ctx.write(" ".join(format_value(a) for a in args), line, col)
        return None
    if name == "len":
        _need(args, name, line, col, {"string", "array"})
        return len(args[0])
    if name == "push":
        _need(args, name, line, col, {"array"})
        if len(args[0]) >= ctx.limits.max_collection_size:
            raise MiniRuntimeError("E411", "Array too large (memory limit)", line, col, True)
        args[0].append(args[1])
        return None
    if name == "pop":
        _need(args, name, line, col, {"array"})
        if not args[0]:
            raise rt_error("E413", "Cannot pop from an empty array", line, col)
        return args[0].pop()
    if name == "str":
        return format_value(args[0])
    if name == "typeof":
        return type_name(args[0])
    if name == "int":
        return _to_int(args[0], line, col)
    if name == "float":
        v = args[0]
        if is_num(v) or type(v) is bool: return float(v)
        if type(v) is str and _FLOAT_RE.match(v.strip()): return float(v.strip())
        raise rt_error("E412", f"Cannot convert {format_value(v, True)} to float", line, col)
    if name == "abs":
        _need(args, name, line, col, {"int", "float"})
        return check_int(abs(args[0]), line, col) if type(args[0]) is int else abs(args[0])
    if name == "sqrt":
        _need(args, name, line, col, {"int", "float"})
        if args[0] < 0: raise rt_error("E403", "sqrt of a negative number", line, col)
        return math.sqrt(args[0])
    if name == "floor":
        _need(args, name, line, col, {"int", "float"})
        v = args[0]
        if type(v) is int: return v
        if v != v or v in (math.inf, -math.inf): raise rt_error("E412", "Cannot floor a non-finite number", line, col)
        return check_int(math.floor(v), line, col)
    if name in ("min", "max"):
        for i, a in enumerate(args):
            _need(args, name, line, col, *([{"int", "float"}] * (i + 1)))
        return min(args) if name == "min" else max(args)
    raise rt_error("E403", f"Unknown built-in '{name}'", line, col)


def _to_int(v, line, col):
    t = type(v)
    if t is int: return v
    if t is bool: return int(v)
    if t is float:
        if v != v or v in (math.inf, -math.inf):
            raise rt_error("E412", "Cannot convert a non-finite float to int", line, col)
        return check_int(int(v), line, col)
    if t is str and _INT_RE.match(v.strip()):
        return check_int(int(v.strip()), line, col)
    raise rt_error("E412", f"Cannot convert {format_value(v, True)} to int", line, col)


def snapshot(vars_: dict, limit: int = 80) -> List[dict]:
    out = []
    for k, v in vars_.items():
        s = format_value(v, True)
        out.append({"name": k, "type": type_name(v), "value": s if len(s) <= limit else s[:limit - 3] + "..."})
    return out
