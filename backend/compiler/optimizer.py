"""IR optimizer (Phase 6): constant folding/propagation, branch folding, dead-code elimination."""
import copy
from typing import Dict

from .errors import MiniRuntimeError
from .ir_generator import Instr, IRFunction, IRProgram, Opnd
from .runtime import Limits, binary_op, unary_op

_JUMPS = ("jmp", "jmpf", "jmpt")


def _temp_defs(fn: IRFunction) -> Dict[int, int]:
    counts: Dict[int, int] = {}
    for i in fn.instrs:
        if i.dst is not None and i.dst.kind == "t":
            counts[i.dst.val] = counts.get(i.dst.val, 0) + 1
    return counts


def _fold_constants(fn, stats) -> bool:
    changed = False
    single = {t for t, c in _temp_defs(fn).items() if c == 1}
    consts: Dict[int, Opnd] = {}
    lim = Limits()

    def sub(o):
        if o is not None and o.kind == "t" and o.val in consts:
            stats["propagated"] += 1
            return consts[o.val]
        return o

    for i in fn.instrs:
        if i.op == "label":
            continue
        for slot in ("a", "b", "c"):
            old = getattr(i, slot)
            new = sub(old)
            if new is not old:
                setattr(i, slot, new); changed = True
        if i.args:
            new_args = [sub(x) for x in i.args]
            if any(x is not y for x, y in zip(new_args, i.args)):
                i.args = new_args; changed = True
        fold, v = False, None
        try:
            if i.op == "binop" and i.a.kind == "c" and i.b.kind == "c":
                v, fold = binary_op(i.sym, i.a.val, i.b.val, i.line, i.col, lim), True
            elif i.op == "unop" and i.a.kind == "c":
                v, fold = unary_op(i.sym, i.a.val, i.line, i.col), True
            elif i.op == "tobool" and i.a.kind == "c" and type(i.a.val) is bool:
                v, fold = i.a.val, True
        except MiniRuntimeError:
            fold = False   # leave runtime errors for run time
        if fold:
            i.op, i.a, i.b, i.sym = "assign", Opnd("c", v), None, None
            stats["folded"] += 1; changed = True
        if i.op == "assign" and i.a.kind == "c" and i.dst.kind == "t" and i.dst.val in single:
            consts[i.dst.val] = i.a
    return changed


def _fold_branches(fn, stats) -> bool:
    changed, out = False, []
    for i in fn.instrs:
        if i.op in ("jmpf", "jmpt") and i.a.kind == "c" and type(i.a.val) is bool and i.sym in ("if", "while", "for", "&&", "||"):
            take = (not i.a.val) if i.op == "jmpf" else i.a.val
            stats["branches"] += 1; changed = True
            if take:
                i.op, i.a, i.sym = "jmp", None, None
                out.append(i)
            continue
        out.append(i)
    fn.instrs = out
    return changed


def _remove_unreachable(fn, stats) -> bool:
    referenced = {i.target for i in fn.instrs if i.op in _JUMPS or i.op == "try"}
    out, reachable, changed = [], True, False
    for i in fn.instrs:
        if i.op == "label":
            if i.target in referenced:
                reachable = True
            out.append(i)
            continue
        if not reachable:
            stats["unreachable"] += 1; changed = True
            continue
        out.append(i)
        if i.op in ("jmp", "ret", "throw"):
            reachable = False
    # drop `goto L` immediately followed by `L:`
    final = []
    for k, i in enumerate(out):
        if i.op == "jmp" and k + 1 < len(out) and out[k + 1].op == "label" and out[k + 1].target == i.target:
            stats["unreachable"] += 1; changed = True
            continue
        final.append(i)
    live = {i.target for i in final if i.op in _JUMPS or i.op == "try"}
    final2 = [i for i in final if i.op != "label" or i.target in live]
    changed = changed or len(final2) != len(final)
    fn.instrs = final2
    return changed


def _remove_dead(fn, stats) -> bool:
    used = set()
    for i in fn.instrs:
        for o in i.operands():
            if o.kind == "t": used.add(o.val)
    out, changed = [], False
    for i in fn.instrs:
        if i.op in ("assign", "newarr") and i.dst.kind == "t" and i.dst.val not in used:
            stats["dead"] += 1; changed = True
            continue
        out.append(i)
    fn.instrs = out
    return changed


def optimize(ir: IRProgram):
    """Return (optimized copy of ir, statistics)."""
    new = copy.deepcopy(ir)
    stats = {"folded": 0, "propagated": 0, "branches": 0, "unreachable": 0, "dead": 0,
             "before": ir.count()}
    for fn in new.functions.values():
        for _ in range(20):
            c = _fold_constants(fn, stats)
            c |= _fold_branches(fn, stats)
            c |= _remove_unreachable(fn, stats)
            c |= _remove_dead(fn, stats)
            if not c:
                break
    stats["after"] = new.count()
    return new, stats
