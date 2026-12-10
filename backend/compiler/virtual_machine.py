"""Bytecode virtual machine (Phase 6): links TAC into code objects and executes them."""
from typing import Dict, List, Optional

from . import runtime as R
from .errors import MiniRuntimeError, MiniThrow
from .ir_generator import Instr, IRProgram, Opnd

_OPCODES = {"assign": "MOV", "jmp": "JMP", "jmpf": "JZ", "jmpt": "JNZ", "call": "CALL", "ret": "RET",
            "newarr": "NEWARR", "idx": "LOADIDX", "setidx": "STOREIDX", "throw": "THROW", "try": "TRY",
            "endtry": "ENDTRY", "tobool": "ASBOOL"}
_BINNAMES = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD", "==": "EQ", "!=": "NE",
             "<": "LT", "<=": "LE", ">": "GT", ">=": "GE"}


class CodeObject:
    def __init__(self, name: str, params: List[str], code: List[Instr]):
        self.name, self.params, self.code = name, params, code


def link(ir: IRProgram) -> Dict[str, CodeObject]:
    """Resolve labels to instruction indexes and drop label pseudo-instructions."""
    objs = {}
    for name, fn in ir.functions.items():
        labels, code = {}, []
        for i in fn.instrs:
            if i.op == "label":
                labels[i.target] = len(code)
            else:
                code.append(i)
        for i in code:
            if i.target is not None:
                i.tpc = labels[i.target]
        objs[name] = CodeObject(name, fn.params, code)
    return objs


def disassemble(objs: Dict[str, CodeObject]) -> List[dict]:
    out = []
    for obj in objs.values():
        lines = []
        for pc, i in enumerate(obj.code):
            if i.op == "binop": name = _BINNAMES[i.sym]
            elif i.op == "unop": name = "NEG" if i.sym == "-" else "NOT"
            else: name = _OPCODES[i.op]
            if i.op in ("jmp",): ops = f"-> {i.tpc:04d}"
            elif i.op in ("jmpf", "jmpt"): ops = f"{i.a}, -> {i.tpc:04d}"
            elif i.op == "try": ops = f"{i.dst}, handler -> {i.tpc:04d}"
            elif i.op == "call": ops = f"{i.dst}, {i.sym}({', '.join(map(str, i.args))})"
            elif i.op == "newarr": ops = f"{i.dst}, [{', '.join(map(str, i.args))}]"
            elif i.op in ("binop",): ops = f"{i.dst}, {i.a}, {i.b}"
            elif i.op == "setidx": ops = f"{i.a}, {i.b}, {i.c}"
            elif i.op == "idx": ops = f"{i.dst}, {i.a}, {i.b}"
            elif i.op in ("assign", "unop", "tobool"): ops = f"{i.dst}, {i.a}"
            elif i.op in ("ret", "throw"): ops = "" if i.a is None else str(i.a)
            else: ops = ""
            lines.append({"pc": pc, "text": f"{pc:04d}  {name:<8} {ops}".rstrip(), "line": i.line})
        out.append({"name": obj.name, "params": obj.params, "code": lines})
    return out


class Frame:
    __slots__ = ("code", "pc", "locals", "temps", "handlers", "ret_dst")

    def __init__(self, code: CodeObject, ret_dst: Optional[Opnd]):
        self.code, self.pc, self.ret_dst = code.code, 0, ret_dst
        self.locals: dict = {}
        self.temps: dict = {}
        self.handlers: list = []


class VirtualMachine:
    def __init__(self, ir: IRProgram, ctx: Optional[R.Context] = None, trace: bool = False, trace_limit: int = 3000):
        self.objs = link(ir)
        self.ctx = ctx or R.Context()
        self.globals: dict = {}
        self.frames: List[Frame] = []
        self.trace: Optional[list] = [] if trace else None
        self.trace_limit = trace_limit
        self.trace_truncated = False
        self.names: List[str] = []   # function name per frame (for traces)

    # -- operand access ---------------------------------------------------------
    def get(self, fr: Frame, o: Opnd):
        k = o.kind
        if k == "c": return o.val
        if k == "t": return fr.temps[o.val]
        try:
            return fr.locals[o.val] if k == "v" else self.globals[o.val]
        except KeyError:
            raise R.rt_error("E404", f"Variable '{o.val}' used before it was initialized") from None

    def put(self, fr: Frame, o: Opnd, v):
        k = o.kind
        if k == "t": fr.temps[o.val] = v
        elif k == "v": fr.locals[o.val] = v
        else: self.globals[o.val] = v

    # -- execution ----------------------------------------------------------------
    def run(self):
        main = self.objs["__main__"]
        self.frames = [Frame(main, None)]
        self.names = ["__main__"]
        while True:
            try:
                self._loop()
                return
            except MiniThrow as t:
                if not self._catch(t.value):
                    raise
            except MiniRuntimeError as e:
                if e.fatal or not self._catch(e.message):
                    raise

    def _catch(self, value) -> bool:
        while self.frames:
            fr = self.frames[-1]
            if fr.handlers:
                pc, opnd = fr.handlers.pop()
                fr.pc = pc
                fr.locals[opnd.val] = value
                return True
            self.frames.pop()
            self.names.pop()
        return False

    def _record(self, fr: Frame, i: Instr):
        if len(self.trace) >= self.trace_limit:
            self.trace_truncated = True
            return None
        gl = R.snapshot(self.globals)
        lc = R.snapshot(fr.locals)
        rec = {"step": len(self.trace), "fn": self.names[-1], "pc": fr.pc - 1, "line": i.line, "instr": str(i),
               "globals": gl, "locals": lc, "stack": list(self.names), "output_len": len(self.ctx.lines)}
        self.trace.append(rec)
        return rec

    def _loop(self):
        ctx, frames, limits = self.ctx, self.frames, self.ctx.limits
        while frames:
            fr = frames[-1]
            i = fr.code[fr.pc]
            fr.pc += 1
            ctx.tick(i.line, i.col)
            rec = self._record(fr, i) if self.trace is not None else None
            op = i.op
            if op == "assign":
                self.put(fr, i.dst, self.get(fr, i.a))
            elif op == "binop":
                self.put(fr, i.dst, R.binary_op(i.sym, self.get(fr, i.a), self.get(fr, i.b), i.line, i.col, limits))
            elif op == "unop":
                self.put(fr, i.dst, R.unary_op(i.sym, self.get(fr, i.a), i.line, i.col))
            elif op == "tobool":
                self.put(fr, i.dst, R.require_bool(self.get(fr, i.a), i.sym, i.line, i.col))
            elif op == "jmp":
                fr.pc = i.tpc
            elif op == "jmpf":
                if not R.require_bool(self.get(fr, i.a), i.sym, i.line, i.col): fr.pc = i.tpc
            elif op == "jmpt":
                if R.require_bool(self.get(fr, i.a), i.sym, i.line, i.col): fr.pc = i.tpc
            elif op == "call":
                args = [self.get(fr, a) for a in i.args]
                obj = self.objs.get(i.sym)
                if obj is None:
                    self.put(fr, i.dst, R.call_builtin(i.sym, args, ctx, i.line, i.col))
                else:
                    if len(frames) >= limits.max_call_depth:
                        raise MiniRuntimeError("E405", f"Stack overflow: call depth exceeded {limits.max_call_depth}", i.line, i.col, True)
                    if len(args) != len(obj.params):
                        raise R.rt_error("E403", f"'{i.sym}' expects {len(obj.params)} argument(s), got {len(args)}", i.line, i.col)
                    nf = Frame(obj, i.dst)
                    nf.locals.update(zip(obj.params, args))
                    frames.append(nf)
                    self.names.append(i.sym)
            elif op == "ret":
                val = self.get(fr, i.a) if i.a is not None else None
                frames.pop()
                self.names.pop()
                if frames:
                    self.put(frames[-1], fr.ret_dst, val)
            elif op == "newarr":
                if len(i.args) > limits.max_collection_size:
                    raise MiniRuntimeError("E411", "Array too large (memory limit)", i.line, i.col, True)
                self.put(fr, i.dst, [self.get(fr, a) for a in i.args])
            elif op == "idx":
                self.put(fr, i.dst, R.index_get(self.get(fr, i.a), self.get(fr, i.b), i.line, i.col))
            elif op == "setidx":
                R.index_set(self.get(fr, i.a), self.get(fr, i.b), self.get(fr, i.c), i.line, i.col)
            elif op == "throw":
                raise MiniThrow(self.get(fr, i.a), i.line, i.col)
            elif op == "try":
                fr.handlers.append((i.tpc, i.dst))
            elif op == "endtry":
                fr.handlers.pop()
            if rec is not None and i.dst is not None and op != "call" or (rec is not None and op == "call" and frames and frames[-1] is fr):
                try:
                    rec["result"] = R.format_value(self.get(fr, i.dst), True)[:60]
                except (KeyError, MiniRuntimeError):
                    pass
