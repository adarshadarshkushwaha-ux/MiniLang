"""AST node definitions (Phase 3). Semantic analysis annotates `symbol` and `stype`."""
from dataclasses import dataclass, field, fields
from typing import Any, List, Optional


def _kw(default=None):
    return field(default=default, kw_only=True, repr=False, compare=False)


@dataclass
class Node:
    line: int = field(default=0, kw_only=True)
    col: int = field(default=0, kw_only=True)
    stype: str = _kw("any")   # statically inferred type (expressions)

    def describe(self) -> str:
        return type(self).__name__


@dataclass
class Program(Node):
    body: List[Node] = field(default_factory=list)


@dataclass
class FnDecl(Node):
    name: str = ""
    params: List[str] = field(default_factory=list)
    body: Any = None
    symbol: Any = _kw()
    param_symbols: list = field(default_factory=list, kw_only=True, repr=False, compare=False)

    def describe(self): return f"fn {self.name}({', '.join(self.params)})"


@dataclass
class VarDecl(Node):
    name: str = ""
    init: Optional[Node] = None
    is_const: bool = False
    symbol: Any = _kw()

    def describe(self): return f"{'const' if self.is_const else 'let'} {self.name}"


@dataclass
class Block(Node):
    body: List[Node] = field(default_factory=list)


@dataclass
class ExprStmt(Node):
    expr: Node = None


@dataclass
class If(Node):
    cond: Node = None
    then: Node = None
    otherwise: Optional[Node] = None


@dataclass
class While(Node):
    cond: Node = None
    body: Node = None


@dataclass
class For(Node):
    init: Optional[Node] = None
    cond: Optional[Node] = None
    step: Optional[Node] = None
    body: Node = None


@dataclass
class Return(Node):
    value: Optional[Node] = None


@dataclass
class Break(Node):
    pass


@dataclass
class Continue(Node):
    pass


@dataclass
class Try(Node):
    body: Node = None
    catch_name: str = ""
    catch_body: Node = None
    catch_symbol: Any = _kw()

    def describe(self): return f"try/catch ({self.catch_name})"


@dataclass
class Throw(Node):
    value: Node = None


@dataclass
class Literal(Node):
    value: Any = None
    kind: str = "null"        # int | float | string | bool | null

    def describe(self):
        if self.kind == "string": return f'"{self.value}"'
        if self.kind == "bool": return "true" if self.value else "false"
        return "null" if self.kind == "null" else str(self.value)


@dataclass
class Identifier(Node):
    name: str = ""
    symbol: Any = _kw()

    def describe(self): return f"Identifier {self.name}"


@dataclass
class Unary(Node):
    op: str = ""
    operand: Node = None

    def describe(self): return f"Unary {self.op}"


@dataclass
class Binary(Node):
    op: str = ""
    left: Node = None
    right: Node = None

    def describe(self): return f"Binary {self.op}"


@dataclass
class Logical(Node):
    op: str = ""
    left: Node = None
    right: Node = None

    def describe(self): return f"Logical {self.op}"


@dataclass
class Assign(Node):
    target: Node = None
    op: str = "="
    value: Node = None

    def describe(self): return f"Assign {self.op}"


@dataclass
class Call(Node):
    callee: Node = None
    args: List[Node] = field(default_factory=list)

    def describe(self): return f"Call {getattr(self.callee, 'name', '?')}()"


@dataclass
class Index(Node):
    obj: Node = None
    index: Node = None


@dataclass
class ArrayLit(Node):
    elements: List[Node] = field(default_factory=list)


def ast_to_dict(root: Node) -> dict:
    """Convert an AST into a JSON tree for the React Flow visualizer."""
    counter = [0]

    def walk(node: Node, edge: str) -> dict:
        counter[0] += 1
        out = {"id": f"n{counter[0]}", "type": type(node).__name__, "label": node.describe(),
               "edge": edge, "line": node.line, "col": node.col, "children": []}
        for f in fields(node):
            val = getattr(node, f.name)
            if isinstance(val, Node):
                out["children"].append(walk(val, f.name))
            elif isinstance(val, list):
                for k, item in enumerate(val):
                    if isinstance(item, Node):
                        out["children"].append(walk(item, f"{f.name}[{k}]"))
        return out

    return walk(root, "")
