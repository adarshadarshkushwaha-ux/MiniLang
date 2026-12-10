"""Symbol table with nested scopes (Phase 4)."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Symbol:
    name: str
    kind: str                    # var | const | param | function | catch
    line: int
    col: int
    is_global: bool = False
    unique: str = ""             # unique name used by the IR (handles shadowing)
    stype: Optional[str] = None  # statically inferred type; None = not yet inferred
    used: bool = False
    assign_count: int = 0
    arity: int = 0
    scope: str = ""


class Scope:
    def __init__(self, parent: Optional["Scope"], label: str):
        self.parent = parent
        self.label = label
        self.symbols: Dict[str, Symbol] = {}


class SymbolTable:
    def __init__(self):
        self.global_scope = Scope(None, "global")
        self.current = self.global_scope
        self.all: List[Symbol] = []
        self._names: Dict[str, int] = {}

    def push(self, label: str) -> Scope:
        self.current = Scope(self.current, label)
        return self.current

    def pop(self) -> Scope:
        done = self.current
        self.current = done.parent
        return done

    def declare(self, name, kind, line, col, arity=0) -> Optional[Symbol]:
        """Declare in the current scope. Returns None when the name already exists there."""
        if name in self.current.symbols:
            return None
        n = self._names.get(name, 0) + 1
        self._names[name] = n
        sym = Symbol(name, kind, line, col, is_global=self.current is self.global_scope,
                     unique=name if n == 1 else f"{name}_{n}", arity=arity, scope=self.current.label)
        if kind in ("param", "catch"):
            sym.stype = "any"
        self.current.symbols[name] = sym
        self.all.append(sym)
        return sym

    def lookup(self, name) -> Optional[Symbol]:
        scope = self.current
        while scope:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None

    def dump(self) -> List[dict]:
        return [{"name": s.name, "kind": s.kind, "type": s.stype or "any", "scope": s.scope,
                 "line": s.line, "col": s.col, "global": s.is_global} for s in self.all]
