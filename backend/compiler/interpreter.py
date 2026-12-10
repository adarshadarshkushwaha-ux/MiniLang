"""Tree-walking interpreter (Phase 5) - the reference implementation of MiniLang semantics."""
from typing import Dict, Optional

from . import ast_nodes as A
from . import runtime as R
from .errors import MiniRuntimeError, MiniThrow


class Environment:
    __slots__ = ("vars", "parent")

    def __init__(self, parent: Optional["Environment"] = None):
        self.vars: dict = {}
        self.parent = parent

    def find(self, name):
        e = self
        while e is not None:
            if name in e.vars:
                return e
            e = e.parent
        return None


class _Signal:
    def __init__(self, kind): self.kind = kind


class _Return:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value


BREAK, CONTINUE = _Signal("break"), _Signal("continue")


class Interpreter:
    def __init__(self, program: A.Program, ctx: Optional[R.Context] = None):
        self.program = program
        self.ctx = ctx or R.Context()
        self.functions: Dict[str, A.FnDecl] = {s.name: s for s in program.body if isinstance(s, A.FnDecl)}
        self.globals = Environment()
        self.depth = 0
        self._x = {A.VarDecl: self._vardecl, A.ExprStmt: self._exprstmt, A.Block: self._block,
                   A.If: self._if, A.While: self._while, A.For: self._for, A.Return: self._return,
                   A.Break: lambda n, e: BREAK, A.Continue: lambda n, e: CONTINUE,
                   A.Try: self._try, A.Throw: self._throw}
        self._e = {A.Literal: lambda n, e: n.value, A.Identifier: self._ident, A.Unary: self._unary,
                   A.Binary: self._binary, A.Logical: self._logical, A.Assign: self._assign,
                   A.Call: self._call, A.Index: self._index, A.ArrayLit: self._array}

    def run(self):
        for s in self.program.body:
            if not isinstance(s, A.FnDecl):
                self.run_stmt(s, self.globals)

    # -- statements ---------------------------------------------------------------
    def run_stmt(self, n, env):
        self.ctx.tick(n.line, n.col)
        return self._x[type(n)](n, env)

    def exec_list(self, body, env):
        for s in body:
            sig = self.run_stmt(s, env)
            if sig is not None:
                return sig
        return None

    def _vardecl(self, n, env):
        env.vars[n.name] = self.evaluate(n.init, env) if n.init is not None else None

    def _exprstmt(self, n, env): self.evaluate(n.expr, env)
    def _block(self, n, env): return self.exec_list(n.body, R_env(env))

    def _cond(self, e, env, what):
        return R.require_bool(self.evaluate(e, env), what, e.line, e.col)

    def _if(self, n, env):
        if self._cond(n.cond, env, "if"):
            return self.run_stmt(n.then, env)
        if n.otherwise is not None:
            return self.run_stmt(n.otherwise, env)

    def _while(self, n, env):
        while self._cond(n.cond, env, "while"):
            self.ctx.tick(n.line, n.col)
            sig = self.run_stmt(n.body, env)
            if sig is BREAK: break
            if isinstance(sig, _Return): return sig

    def _for(self, n, env):
        fenv = Environment(env)
        if n.init is not None: self.run_stmt(n.init, fenv)
        while n.cond is None or self._cond(n.cond, fenv, "for"):
            self.ctx.tick(n.line, n.col)
            sig = self.run_stmt(n.body, fenv)
            if sig is BREAK: break
            if isinstance(sig, _Return): return sig
            if n.step is not None: self.evaluate(n.step, fenv)

    def _return(self, n, env):
        return _Return(self.evaluate(n.value, env) if n.value is not None else None)

    def _throw(self, n, env):
        raise MiniThrow(self.evaluate(n.value, env), n.line, n.col)

    def _try(self, n, env):
        caught, has = None, False
        try:
            return self.run_stmt(n.body, env)
        except MiniThrow as t:
            caught, has = t.value, True
        except MiniRuntimeError as e:
            if e.fatal: raise
            caught, has = e.message, True
        if has:
            cenv = Environment(env)
            cenv.vars[n.catch_name] = caught
            return self.exec_list(n.catch_body.body, cenv)

    # -- expressions --------------------------------------------------------------
    def evaluate(self, n, env):
        return self._e[type(n)](n, env)

    def _ident(self, n, env):
        e = env.find(n.name)
        if e is None:
            raise R.rt_error("E404", f"Variable '{n.name}' used before it was initialized", n.line, n.col)
        return e.vars[n.name]

    def _unary(self, n, env): return R.unary_op(n.op, self.evaluate(n.operand, env), n.line, n.col)

    def _binary(self, n, env):
        a = self.evaluate(n.left, env)
        b = self.evaluate(n.right, env)
        return R.binary_op(n.op, a, b, n.line, n.col, self.ctx.limits)

    def _logical(self, n, env):
        left = R.require_bool(self.evaluate(n.left, env), n.op, n.line, n.col)
        if n.op == "&&" and not left: return False
        if n.op == "||" and left: return True
        return R.require_bool(self.evaluate(n.right, env), n.op, n.line, n.col)

    def _assign(self, n, env):
        t, op = n.target, n.op[:-1]
        if isinstance(t, A.Identifier):
            owner = env.find(t.name)
            if owner is None:
                raise R.rt_error("E404", f"Variable '{t.name}' used before it was initialized", t.line, t.col)
            if op:
                cur = owner.vars[t.name]
                val = R.binary_op(op, cur, self.evaluate(n.value, env), n.line, n.col, self.ctx.limits)
            else:
                val = self.evaluate(n.value, env)
            owner.vars[t.name] = val
            return val
        obj = self.evaluate(t.obj, env)
        idx = self.evaluate(t.index, env)
        if op:
            cur = R.index_get(obj, idx, t.line, t.col)
            val = R.binary_op(op, cur, self.evaluate(n.value, env), n.line, n.col, self.ctx.limits)
        else:
            val = self.evaluate(n.value, env)
        R.index_set(obj, idx, val, t.line, t.col)
        return val

    def _index(self, n, env):
        return R.index_get(self.evaluate(n.obj, env), self.evaluate(n.index, env), n.line, n.col)

    def _array(self, n, env):
        if len(n.elements) > self.ctx.limits.max_collection_size:
            raise MiniRuntimeError("E411", "Array too large (memory limit)", n.line, n.col, True)
        return [self.evaluate(e, env) for e in n.elements]

    def _call(self, n, env):
        name = n.callee.name
        args = [self.evaluate(a, env) for a in n.args]
        self.ctx.tick(n.line, n.col)
        fn = self.functions.get(name)
        if fn is None:
            return R.call_builtin(name, args, self.ctx, n.line, n.col)
        if len(args) != len(fn.params):
            raise R.rt_error("E403", f"'{name}' expects {len(fn.params)} argument(s), got {len(args)}", n.line, n.col)
        if self.depth >= self.ctx.limits.max_call_depth:
            raise MiniRuntimeError("E405", f"Stack overflow: call depth exceeded {self.ctx.limits.max_call_depth}", n.line, n.col, True)
        fenv = Environment(self.globals)
        fenv.vars.update(zip(fn.params, args))
        self.depth += 1
        try:
            sig = self.exec_list(fn.body.body, fenv)
        finally:
            self.depth -= 1
        return sig.value if isinstance(sig, _Return) else None


def R_env(env): return Environment(env)
