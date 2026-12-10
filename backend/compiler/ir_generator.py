"""Intermediate code generation (Phase 6): AST -> three-address code (TAC)."""
from typing import Dict, List, Optional

from . import ast_nodes as A
from .runtime import format_value


class Opnd:
    """Operand: kind 'c' constant, 't' temporary, 'v' local variable, 'g' global variable."""
    __slots__ = ("kind", "val")

    def __init__(self, kind, val):
        self.kind, self.val = kind, val

    def __str__(self):
        if self.kind == "c": return format_value(self.val, True)
        if self.kind == "t": return f"t{self.val}"
        return str(self.val)

    __repr__ = __str__


class Instr:
    __slots__ = ("op", "dst", "a", "b", "c", "sym", "args", "target", "line", "col", "tpc")

    def __init__(self, op, dst=None, a=None, b=None, c=None, sym=None, args=None, target=None, line=0, col=0):
        self.op, self.dst, self.a, self.b, self.c = op, dst, a, b, c
        self.sym, self.args, self.target, self.line, self.col, self.tpc = sym, args, target, line, col, -1

    def operands(self):
        out = [x for x in (self.a, self.b, self.c) if x is not None]
        return out + list(self.args or [])

    def __str__(self):
        op = self.op
        if op == "label": return f"{self.target}:"
        if op == "assign": return f"{self.dst} = {self.a}"
        if op == "binop": return f"{self.dst} = {self.a} {self.sym} {self.b}"
        if op == "unop": return f"{self.dst} = {self.sym}{self.a}"
        if op == "tobool": return f"{self.dst} = bool({self.a})"
        if op == "jmp": return f"goto {self.target}"
        if op == "jmpf": return f"ifFalse {self.a} goto {self.target}"
        if op == "jmpt": return f"ifTrue {self.a} goto {self.target}"
        if op == "call": return f"{self.dst} = call {self.sym}({', '.join(map(str, self.args))})"
        if op == "ret": return "return" if self.a is None else f"return {self.a}"
        if op == "newarr": return f"{self.dst} = [{', '.join(map(str, self.args))}]"
        if op == "idx": return f"{self.dst} = {self.a}[{self.b}]"
        if op == "setidx": return f"{self.a}[{self.b}] = {self.c}"
        if op == "throw": return f"throw {self.a}"
        if op == "try": return f"try catch->{self.target} as {self.dst}"
        if op == "endtry": return "endtry"
        return op


class IRFunction:
    def __init__(self, name: str, params: List[str]):
        self.name, self.params = name, params
        self.instrs: List[Instr] = []


class IRProgram:
    def __init__(self):
        self.functions: Dict[str, IRFunction] = {}

    def count(self) -> int:
        return sum(1 for f in self.functions.values() for i in f.instrs if i.op != "label")

    def to_listing(self) -> List[dict]:
        out = []
        for f in self.functions.values():
            code = [{"text": str(i), "line": i.line, "op": i.op} for i in f.instrs]
            out.append({"name": f.name, "params": f.params, "code": code})
        return out


class IRGenerator:
    def __init__(self, program: A.Program):
        self.program = program
        self.ir = IRProgram()
        self.f: Optional[IRFunction] = None
        self.ntemp = 0
        self.nlabel = 0
        self.loops: list = []        # (break_label, continue_label, try_depth)
        self.try_depth = 0

    # -- helpers ----------------------------------------------------------------
    def emit(self, op, node=None, **kw) -> Instr:
        i = Instr(op, line=node.line if node else 0, col=node.col if node else 0, **kw)
        self.f.instrs.append(i)
        return i

    def temp(self) -> Opnd:
        self.ntemp += 1
        return Opnd("t", self.ntemp)

    def label(self) -> str:
        self.nlabel += 1
        return f"L{self.nlabel}"

    def place(self, label):
        self.emit("label", target=label)

    @staticmethod
    def var(sym) -> Opnd:
        return Opnd("g" if sym.is_global else "v", sym.unique)

    # -- program ----------------------------------------------------------------
    def generate(self) -> IRProgram:
        fns = [s for s in self.program.body if isinstance(s, A.FnDecl)]
        self._begin("__main__", [])
        for s in self.program.body:
            if not isinstance(s, A.FnDecl):
                self.stmt(s)
        self.emit("ret")
        for fn in fns:
            self._begin(fn.name, [p.unique for p in fn.param_symbols])
            for s in fn.body.body:
                self.stmt(s)
            self.emit("ret")
        return self.ir

    def _begin(self, name, params):
        self.f = IRFunction(name, params)
        self.ir.functions[name] = self.f
        self.ntemp, self.loops, self.try_depth = 0, [], 0

    # -- statements ---------------------------------------------------------------
    def stmt(self, n):
        getattr(self, "s_" + type(n).__name__)(n)

    def s_VarDecl(self, n):
        v = self.expr(n.init) if n.init is not None else Opnd("c", None)
        self.emit("assign", n, dst=self.var(n.symbol), a=v)

    def s_ExprStmt(self, n): self.expr(n.expr)

    def s_Block(self, n):
        for s in n.body: self.stmt(s)

    def s_If(self, n):
        c = self.expr(n.cond)
        l_else = self.label()
        self.emit("jmpf", n.cond, a=c, target=l_else, sym="if")
        self.stmt(n.then)
        if n.otherwise is not None:
            l_end = self.label()
            self.emit("jmp", target=l_end)
            self.place(l_else)
            self.stmt(n.otherwise)
            self.place(l_end)
        else:
            self.place(l_else)

    def s_While(self, n):
        l_start, l_end = self.label(), self.label()
        self.place(l_start)
        c = self.expr(n.cond)
        self.emit("jmpf", n.cond, a=c, target=l_end, sym="while")
        self.loops.append((l_end, l_start, self.try_depth))
        self.stmt(n.body)
        self.loops.pop()
        self.emit("jmp", target=l_start)
        self.place(l_end)

    def s_For(self, n):
        if n.init is not None: self.stmt(n.init)
        l_start, l_cont, l_end = self.label(), self.label(), self.label()
        self.place(l_start)
        if n.cond is not None:
            c = self.expr(n.cond)
            self.emit("jmpf", n.cond, a=c, target=l_end, sym="for")
        self.loops.append((l_end, l_cont, self.try_depth))
        self.stmt(n.body)
        self.loops.pop()
        self.place(l_cont)
        if n.step is not None: self.expr(n.step)
        self.emit("jmp", target=l_start)
        self.place(l_end)

    def s_Return(self, n):
        self.emit("ret", n, a=self.expr(n.value) if n.value is not None else None)

    def _jump_out(self, n, which):
        l_break, l_cont, depth = self.loops[-1]
        for _ in range(self.try_depth - depth):
            self.emit("endtry", n)
        self.emit("jmp", n, target=l_break if which == "break" else l_cont)

    def s_Break(self, n): self._jump_out(n, "break")
    def s_Continue(self, n): self._jump_out(n, "continue")

    def s_Throw(self, n): self.emit("throw", n, a=self.expr(n.value))

    def s_Try(self, n):
        l_catch, l_end = self.label(), self.label()
        self.emit("try", n, dst=self.var(n.catch_symbol), target=l_catch)
        self.try_depth += 1
        self.stmt(n.body)
        self.try_depth -= 1
        self.emit("endtry", n)
        self.emit("jmp", target=l_end)
        self.place(l_catch)
        self.stmt(n.catch_body)
        self.place(l_end)

    # -- expressions --------------------------------------------------------------
    def expr(self, n) -> Opnd:
        return getattr(self, "e_" + type(n).__name__)(n)

    def seq(self, nodes) -> List[Opnd]:
        """Lower operands left-to-right; snapshot variables that later operands could modify."""
        ops, marks = [], []
        for nd in nodes:
            ops.append(self.expr(nd))
            marks.append(len(self.f.instrs))
        end = len(self.f.instrs)
        for i in range(len(ops) - 1, -1, -1):
            if ops[i].kind in ("v", "g") and end > marks[i]:
                t = self.temp()
                self.f.instrs.insert(marks[i], Instr("assign", dst=t, a=ops[i], line=nodes[i].line, col=nodes[i].col))
                ops[i] = t
        return ops

    def e_Literal(self, n): return Opnd("c", n.value)
    def e_Identifier(self, n): return self.var(n.symbol)

    def e_Unary(self, n):
        a = self.expr(n.operand)
        t = self.temp()
        self.emit("unop", n, dst=t, a=a, sym=n.op)
        return t

    def e_Binary(self, n):
        a, b = self.seq([n.left, n.right])
        t = self.temp()
        self.emit("binop", n, dst=t, a=a, b=b, sym=n.op)
        return t

    def e_Logical(self, n):
        res, l_end = self.temp(), self.label()
        self.emit("assign", n, dst=res, a=self.expr(n.left))
        self.emit("jmpf" if n.op == "&&" else "jmpt", n, a=res, target=l_end, sym=n.op)
        self.emit("tobool", n, dst=res, a=self.expr(n.right), sym=n.op)
        self.place(l_end)
        return res

    def e_Assign(self, n):
        t = n.target
        op = n.op[:-1]
        if isinstance(t, A.Identifier):
            v = self.var(t.symbol)
            if op:
                a, b = self.seq([t, n.value])
                tmp = self.temp()
                self.emit("binop", n, dst=tmp, a=a, b=b, sym=op)
                self.emit("assign", n, dst=v, a=tmp)
            else:
                self.emit("assign", n, dst=v, a=self.expr(n.value))
            return v
        if op:
            obj, idx = self.seq([t.obj, t.index])
            obj, idx = self._pin(obj, t.obj), self._pin(idx, t.index)
            cur = self.temp()
            self.emit("idx", t, dst=cur, a=obj, b=idx)
            rhs = self.expr(n.value)
            res = self.temp()
            self.emit("binop", n, dst=res, a=cur, b=rhs, sym=op)
            self.emit("setidx", t, a=obj, b=idx, c=res)
            return res
        obj, idx, val = self.seq([t.obj, t.index, n.value])
        self.emit("setidx", t, a=obj, b=idx, c=val)
        return val

    def _pin(self, o: Opnd, node) -> Opnd:
        if o.kind in ("v", "g"):
            t = self.temp()
            self.emit("assign", node, dst=t, a=o)
            return t
        return o

    def e_Call(self, n):
        args = self.seq(n.args)
        t = self.temp()
        self.emit("call", n, dst=t, sym=n.callee.name, args=args)
        return t

    def e_Index(self, n):
        a, b = self.seq([n.obj, n.index])
        t = self.temp()
        self.emit("idx", n, dst=t, a=a, b=b)
        return t

    def e_ArrayLit(self, n):
        args = self.seq(n.elements)
        t = self.temp()
        self.emit("newarr", n, dst=t, args=args)
        return t


def generate_ir(program: A.Program) -> IRProgram:
    return IRGenerator(program).generate()
