import unittest
from compiler.pipeline import compile_source, execute
from tests.helpers import all_engines


def ir_text(res, optimized):
    ir = res.ir_opt if optimized else res.ir
    return "\n".join(str(i) for f in ir.functions.values() for i in f.instrs)


class OptimizerTests(unittest.TestCase):
    def test_constant_folding(self):
        res = compile_source("let x = 2 * 3 + 4; print(x);", True)
        self.assertIn("x = 10", ir_text(res, True))
        self.assertNotIn("*", ir_text(res, True))
        self.assertGreater(res.opt_stats["folded"], 0)

    def test_constant_branch_and_dead_code(self):
        res = compile_source('if (false) { print("no"); } print("yes");', True)
        t = ir_text(res, True)
        self.assertNotIn('"no"', t); self.assertIn('"yes"', t)
        self.assertGreater(res.opt_stats["branches"], 0)

    def test_unreachable_after_return(self):
        res = compile_source('fn f() { return 1; print("x"); } print(f());', True)
        self.assertNotIn('"x"', ir_text(res, True))

    def test_while_false_removed(self):
        res = compile_source('while (1 > 2) { print("loop"); } print("end");', True)
        self.assertNotIn('"loop"', ir_text(res, True))

    def test_instruction_count_reduces(self):
        res = compile_source("let a = 1 + 2; let b = a + (3 * 4); if (true) { print(b); } else { print(0); }", True)
        self.assertLess(res.opt_stats["after"], res.opt_stats["before"])

    def test_errors_are_not_folded_away(self):
        for src in ("print(1 / 0);", 'try { print(1 / 0); } catch (e) { print("c"); }', "print(9223372036854775807 + 1);"):
            outs = all_engines(src)
            self.assertEqual(len({o for o in outs}), 1, src)

    def test_original_ir_untouched(self):
        res = compile_source("let x = 1 + 2; print(x);", True)
        self.assertIn("+", ir_text(res, False))

    def test_logical_ops_still_short_circuit(self):
        src = 'fn t() { print("t"); return true; } print(true || t(), false && t(), (1 < 2) && t());'
        self.assertEqual(len(set(all_engines(src))), 1)


if __name__ == "__main__":
    unittest.main()
