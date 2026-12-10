"""Semantic analysis (Phase 4): name resolution (Resolver) + static type inference (TypeChecker)."""
from typing import List, Tuple

from . import ast_nodes as A
from .errors import Diagnostic, error, warning
from .runtime import BUILTIN_SIGS, NUM
from .symbol_table import SymbolTable


class Resolver:
    """Pass 1: scopes, declarations, const/arity/placement rules, unused & unreachable warnings."""

    def __init__(self, program: A.Program):
        self.program = program
        self.table = SymbolTable()
        self.diags: List[Diagnostic] = []
        self.fn = None
        self.loops = 0

    def err(self, code, msg, n): self.diags.append(error(code, msg, n.line, n.col, "semantic"))
    def warn(self, code, msg, n): self.diags.append(warning(code, msg, n.line, n.col))

    def run(self):
        fns = [s for s in self.program.body if isinstance(s, A.FnDecl)]
        for f in fns:
            if f.name in BUILTIN_SIGS:
                self.err("E311", f"Cannot redefine built-in function '{f.name}'", f)
                continue
            sym = self.table.declare(f.name, "function", f.line, f.col, arity=len(f.params))
            if sym is None:
                self.err("E302", f"Function '{f.name}' is already declared", f)
            else:
                f.symbol = sym
        self.stmts([s for s in self.program.body if not isinstance(s, A.FnDecl)])
        for f in fns:
            self.function(f)
        self.check_unused(self.table.global_scope)
        return self.diags

    def function(self, f: A.FnDecl):
        self.table.push(f"fn {f.name}")
        self.fn, self.loops = f, 0
        for p in f.params:
            sym = self.table.declare(p, "param", f.line, f.col)
            if sym is None:
                self.err("E302", f"Duplicate parameter '{p}' in function '{f.name}'", f)
            f.param_symbols.append(sym)
        self.stmts(f.body.body)
        self.check_unused(self.table.pop())
        self.fn = None

    def check_unused(self, scope):
        for s in scope.symbols.values():
            if s.kind in ("var", "const") and not s.used and not s.name.startswith("_"):
                self.diags.append(warning("W101", f"Variable '{s.name}' is declared but never used", s.line, s.col))

    # -- statements ---------------------------------------------------------------
    def stmts(self, body):
        terminated = warned = False
        for s in body:
            if terminated and not warned:
                self.warn("W102", "Unreachable code", s)
                warned = True
            self.stmt(s)
            if isinstance(s, (A.Return, A.Break, A.Continue, A.Throw)):
                terminated = True

    def scoped_block(self, block: A.Block, label="block"):
        self.table.push(f"{label}@{block.line}")
        self.stmts(block.body)
        self.check_unused(self.table.pop())

    def stmt(self, n):
        if isinstance(n, A.VarDecl):
            if n.init is not None:
                self.expr(n.init)
            sym = self.table.declare(n.name, "const" if n.is_const else "var", n.line, n.col)
            if sym is None:
                prev = self.table.current.symbols[n.name]
                self.err("E302", f"'{n.name}' is already declared in this scope (line {prev.line})", n)
            n.symbol = sym
        elif isinstance(n, A.ExprStmt):
            self.expr(n.expr)
        elif isinstance(n, A.Block):
            self.scoped_block(n)
        elif isinstance(n, A.If):
            self.expr(n.cond)
            self.scoped_block(n.then)
            if n.otherwise is not None:
                self.stmt(n.otherwise) if isinstance(n.otherwise, A.If) else self.scoped_block(n.otherwise)
        elif isinstance(n, A.While):
            self.expr(n.cond)
            self.loops += 1
            self.scoped_block(n.body)
            self.loops -= 1
        elif isinstance(n, A.For):
            self.table.push(f"for@{n.line}")
            if n.init is not None: self.stmt(n.init)
            if n.cond is not None: self.expr(n.cond)
            if n.step is not None: self.expr(n.step)
            self.loops += 1
            self.scoped_block(n.body)
            self.loops -= 1
            self.check_unused(self.table.pop())
        elif isinstance(n, A.Return):
            if self.fn is None:
                self.err("E306", "'return' outside of a function", n)
            if n.value is not None: self.expr(n.value)
        elif isinstance(n, (A.Break, A.Continue)):
            if self.loops == 0:
                self.err("E307", f"'{'break' if isinstance(n, A.Break) else 'continue'}' outside of a loop", n)
        elif isinstance(n, A.Try):
            self.scoped_block(n.body, "try")
            self.table.push(f"catch@{n.line}")
            n.catch_symbol = self.table.declare(n.catch_name, "catch", n.line, n.col)
            self.stmts(n.catch_body.body)
            self.check_unused(self.table.pop())
        elif isinstance(n, A.Throw):
            self.expr(n.value)

    # -- expressions --------------------------------------------------------------
    def expr(self, n):
        if isinstance(n, A.Identifier):
            sym = self.table.lookup(n.name)
            if sym is None:
                if n.name in BUILTIN_SIGS:
                    self.err("E313", f"Built-in function '{n.name}' cannot be used as a value", n)
                else:
                    self.err("E301", f"Undefined variable '{n.name}'", n)
            elif sym.kind == "function":
                self.err("E313", f"Function '{n.name}' cannot be used as a value (functions are not first-class)", n)
            else:
                sym.used = True
                n.symbol = sym
        elif isinstance(n, A.Unary):
            self.expr(n.operand)
        elif isinstance(n, (A.Binary, A.Logical)):
            self.expr(n.left); self.expr(n.right)
        elif isinstance(n, A.Assign):
            self.assign(n)
        elif isinstance(n, A.Call):
            self.call(n)
        elif isinstance(n, A.Index):
            self.expr(n.obj); self.expr(n.index)
        elif isinstance(n, A.ArrayLit):
            for e in n.elements: self.expr(e)

    def assign(self, n: A.Assign):
        t = n.target
        if isinstance(t, A.Identifier):
            sym = self.table.lookup(t.name)
            if sym is None:
                self.err("E301", f"Undefined variable '{t.name}'", t)
            elif sym.kind == "const":
                self.err("E303", f"Cannot assign to constant '{t.name}'", t)
            elif sym.kind == "function":
                self.err("E303", f"Cannot assign to function '{t.name}'", t)
            else:
                sym.assign_count += 1
                if n.op != "=": sym.used = True
                t.symbol = sym
        else:
            self.expr(t)
        self.expr(n.value)

    def call(self, n: A.Call):
        name = n.callee.name
        sym = self.table.lookup(name)
        if sym is not None and sym.kind == "function":
            sym.used = True
            n.callee.symbol = sym
            if len(n.args) != sym.arity:
                self.err("E304", f"Function '{name}' expects {sym.arity} argument(s) but got {len(n.args)}", n)
        elif sym is not None:
            self.err("E308", f"'{name}' is not a function", n)
        elif name in BUILTIN_SIGS:
            sig = BUILTIN_SIGS[name]
            if len(n.args) < sig.min or (sig.max is not None and len(n.args) > sig.max):
                want = f"{sig.min}" if sig.min == sig.max else f"at least {sig.min}" if sig.max is None else f"{sig.min}-{sig.max}"
                self.err("E304", f"Built-in '{name}' expects {want} argument(s) but got {len(n.args)}", n)
        else:
            self.err("E308", f"Undefined function '{name}'", n)
        for a in n.args:
            self.expr(a)


class TypeChecker:
    """Pass 2: flow-insensitive type inference to a fixpoint, then error reporting."""

    def __init__(self, program: A.Program, report: bool):
        self.program, self.report = program, report
        self.diags: List[Diagnostic] = []
        self.changed = False

    def err(self, code, msg, n):
        if self.report:
            self.diags.append(error(code, msg, n.line, n.col, "semantic"))

    def run(self):
        top = [s for s in self.program.body if not isinstance(s, A.FnDecl)]
        fns = [s for s in self.program.body if isinstance(s, A.FnDecl)]
        for s in top: self.stmt(s)
        for f in fns: self.stmt(f.body)
        return self.diags

    def merge(self, sym, t):
        if sym is None: return
        if sym.stype is None:
            sym.stype = t
        elif sym.stype != t and sym.stype != "any":
            sym.stype = "any"
            self.changed = True

    def cond(self, e):
        t = self.expr(e)
        if t not in ("bool", "any"):
            self.err("E309", f"Condition must be bool, found {t}", e)

    def stmt(self, n):
        if n is None: return
        if isinstance(n, A.VarDecl):
            self.merge(n.symbol, self.expr(n.init) if n.init is not None else "null")
        elif isinstance(n, A.ExprStmt):
            self.expr(n.expr)
        elif isinstance(n, A.Block):
            for s in n.body: self.stmt(s)
        elif isinstance(n, A.If):
            self.cond(n.cond); self.stmt(n.then); self.stmt(n.otherwise)
        elif isinstance(n, A.While):
            self.cond(n.cond); self.stmt(n.body)
        elif isinstance(n, A.For):
            self.stmt(n.init)
            if n.cond is not None: self.cond(n.cond)
            if n.step is not None: self.expr(n.step)
            self.stmt(n.body)
        elif isinstance(n, A.Return):
            if n.value is not None: self.expr(n.value)
        elif isinstance(n, A.Try):
            self.stmt(n.body); self.stmt(n.catch_body)
        elif isinstance(n, A.Throw):
            self.expr(n.value)

    def bin_type(self, op, lt, rt, n):
        known = lt != "any" and rt != "any"
        if op in ("==", "!="): return "bool"
        cmp_ = op in ("<", "<=", ">", ">=")
        if not known:
            return "bool" if cmp_ else "float" if op == "/" else "int" if op == "%" else "any"
        if op == "+":
            if lt in NUM and rt in NUM: return "float" if "float" in (lt, rt) else "int"
            if lt == rt == "string": return "string"
        elif op in ("-", "*"):
            if lt in NUM and rt in NUM: return "float" if "float" in (lt, rt) else "int"
        elif op == "/":
            if lt in NUM and rt in NUM: return "float"
        elif op == "%":
            if lt == rt == "int": return "int"
        elif cmp_:
            if (lt in NUM and rt in NUM) or lt == rt == "string": return "bool"
        self.err("E305", f"Operator '{op}' cannot be applied to '{lt}' and '{rt}'", n)
        return "bool" if cmp_ else "any"

    def expr(self, n) -> str:
        t = self._expr(n)
        n.stype = t
        return t

    def _expr(self, n) -> str:
        if isinstance(n, A.Literal): return n.kind
        if isinstance(n, A.Identifier): return (n.symbol.stype or "any") if n.symbol else "any"
        if isinstance(n, A.ArrayLit):
            for e in n.elements: self.expr(e)
            return "array"
        if isinstance(n, A.Unary):
            t = self.expr(n.operand)
            if n.op == "-":
                if t in NUM or t == "any": return t
                self.err("E305", f"Unary '-' cannot be applied to '{t}'", n)
                return "any"
            if t in ("bool", "any"): return "bool"
            self.err("E305", f"'!' requires bool, found '{t}'", n)
            return "bool"
        if isinstance(n, A.Logical):
            for side in (n.left, n.right):
                t = self.expr(side)
                if t not in ("bool", "any"):
                    self.err("E305", f"Operands of '{n.op}' must be bool, found '{t}'", side)
            return "bool"
        if isinstance(n, A.Binary):
            return self.bin_type(n.op, self.expr(n.left), self.expr(n.right), n)
        if isinstance(n, A.Index):
            ot, it = self.expr(n.obj), self.expr(n.index)
            if ot not in ("any", "array", "string"):
                self.err("E310", f"Cannot index a value of type '{ot}'", n)
            if it not in ("any", "int"):
                self.err("E310", f"Index must be int, found '{it}'", n.index)
            return "string" if ot == "string" else "any"
        if isinstance(n, A.Assign):
            return self.assign(n)
        if isinstance(n, A.Call):
            return self.call(n)
        return "any"

    def assign(self, n: A.Assign) -> str:
        t = n.target
        if isinstance(t, A.Identifier):
            cur = (t.symbol.stype or "any") if t.symbol else "any"
            t.stype = cur
            vt = self.expr(n.value)
            res = vt if n.op == "=" else self.bin_type(n.op[:-1], cur, vt, n)
            self.merge(t.symbol, res)
            return res
        ot = self.expr(t.obj) if isinstance(t, A.Index) else "any"
        if isinstance(t, A.Index):
            it = self.expr(t.index)
            if ot == "string":
                self.err("E310", "Strings are immutable; cannot assign to an index", t)
            elif ot not in ("any", "array"):
                self.err("E310", f"Cannot index a value of type '{ot}'", t)
            if it not in ("any", "int"):
                self.err("E310", f"Index must be int, found '{it}'", t.index)
        vt = self.expr(n.value)
        return vt if n.op == "=" else self.bin_type(n.op[:-1], "any", vt, n)

    def call(self, n: A.Call) -> str:
        types = [self.expr(a) for a in n.args]
        sig = BUILTIN_SIGS.get(n.callee.name) if n.callee.symbol is None else None
        if sig is None: return "any"
        name = n.callee.name
        for i, allowed in enumerate(sig.params):
            if allowed and i < len(types) and types[i] != "any" and types[i] not in allowed:
                self.err("E305", f"Argument {i + 1} of '{name}' must be {' or '.join(sorted(allowed))}, found '{types[i]}'", n.args[i])
        if name in ("min", "max"):
            for a, t in zip(n.args, types):
                if t not in NUM and t != "any":
                    self.err("E305", f"Arguments of '{name}' must be numbers, found '{t}'", a)
        return sig.ret


def analyze(program: A.Program) -> Tuple[List[Diagnostic], SymbolTable]:
    resolver = Resolver(program)
    diags = list(resolver.run())
    for _ in range(25):
        tc = TypeChecker(program, report=False)
        tc.run()
        if not tc.changed:
            break
    diags += TypeChecker(program, report=True).run()
    return sorted(diags, key=lambda d: (d.line, d.col)), resolver.table
