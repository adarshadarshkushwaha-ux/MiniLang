"""Interpreter, VM and optimized VM must agree on every program."""
import unittest
from api.samples import SAMPLES
from compiler.pipeline import compile_source
from compiler import runtime as R
from tests.helpers import all_engines, run

PROGRAMS = {
    "arith": 'print(1 + 2 * 3, 10 / 4, 10 / 2, 7 % 3, -7 % 3, 7 % -3, 2 * (3 + 4), 1.5 + 1, -(-3));',
    "strings": 'print("a" + "b", "abc" < "abd", "x" == "x", "ab"[1], len("hello"), str(12) + "!");',
    "equality": 'print(1 == 1.0, true == 1, null == null, [1, [2]] == [1, [2]], "1" == 1, [1] != [2]);',
    "short_circuit": 'fn boom() { print("boom"); return true; } print(false && boom(), true || boom(), true && boom());',
    "compound": 'let a = [1, 2, 3]; a[1] += 10; a[2] *= 4; let s = 5; s -= 1; s *= 3; s %= 5; s /= 4; print(a, s);',
    "assign_expr": 'let a = 0; let b = 0; a = b = 7; print(a, b, (a = 1) + a);',
    "eval_order": 'let g = 1; fn bump() { g = g + 10; return 1; } print(g + bump(), g);',
    "snapshot_args": 'let x = 1; fn f(a, b) { return a * 10 + b; } print(f(x, x = 2), x);',
    "array_alias": 'let a = [1]; let b = a; push(b, 2); print(a, len(a), pop(a), a);',
    "nested_loops": 'let n = 0; for (let i = 0; i < 4; i += 1) { for (let j = 0; j < 4; j += 1) { if (j == 2) { continue; } if (i == 3) { break; } n += 1; } } print(n);',
    "while_break": 'let i = 0; while (true) { i += 1; if (i > 4) { break; } } print(i);',
    "recursion": 'fn s(n) { if (n == 0) { return 0; } return n + s(n - 1); } print(s(200));',
    "mutual": 'fn even(n) { if (n == 0) { return true; } return odd(n - 1); } fn odd(n) { if (n == 0) { return false; } return even(n - 1); } print(even(10), odd(7));',
    "globals_in_fn": 'let counter = 0; fn inc() { counter += 1; return counter; } inc(); inc(); print(inc(), counter);',
    "shadowing": 'let x = 1; { let x = 2; { let x = 3; print(x); } print(x); } print(x); for (let x = 0; x < 1; x += 1) { print(x); } print(x);',
    "try_catch": 'try { throw "a"; } catch (e) { print("caught", e); } try { print(1 / 0); } catch (e) { print(e); } try { print("fine"); } catch (e) { print("no"); }',
    "try_nested_fn": 'fn bad() { throw [1, 2]; } fn mid() { bad(); return 1; } try { mid(); } catch (e) { print("got", e); } print("after");',
    "try_break": 'for (let i = 0; i < 5; i += 1) { try { if (i == 2) { break; } print(i); } catch (e) { } } print("done");',
    "try_continue_return": 'fn f() { for (let i = 0; i < 3; i += 1) { try { if (i == 1) { continue; } if (i == 2) { return "r"; } print("i", i); } catch (e) { print("no"); } } } print(f());',
    "try_rethrow": 'try { try { throw 1; } catch (a) { throw a + 1; } } catch (b) { print("outer", b); }',
    "catch_runtime_msgs": 'let a = [1]; try { a[5]; } catch (e) { print(e); } let q = 1; q = "a"; try { q - 1; } catch (e) { print(e); } try { int("zz"); } catch (e) { print(e); } try { pop([]); } catch (e) { print(e); }',
    "builtins": 'print(abs(-3), abs(-2.5), sqrt(16), floor(3.9), floor(-3.1), min(3, 1, 2), max(1, 2.5), int(3.9), int(-3.9), int("12"), float("1.5"), float(2), typeof(null), typeof(1.0), typeof(true), typeof("s"), typeof([]));',
    "format": 'print([1, "a\\"b", [true, null], 2.0], "tab\\tx", str([1, "s"]), str("s"));',
    "int_edges": 'print(9223372036854775807, -9223372036854775807 - 1);',
    "empty_for": 'let i = 0; for (;;) { i += 1; if (i == 3) { break; } } print(i);',
    "const_array": 'const a = [1, 2]; push(a, 3); a[0] = 9; print(a);',
    "null_default": 'let u; print(u, typeof(u)); u = 3; print(u);',
    "fn_no_return": 'fn f() { } print(f(), typeof(f()));',
}

ERROR_PROGRAMS = {
    "div0": ("print(1 / 0);", "E401"), "mod0": ("print(1 % 0);", "E401"),
    "oob": ("let a = [1]; print(a[1]);", "E402"), "neg_idx": ("let a = [1]; print(a[-1]);", "E402"),
    "type": ('let a = 1; let b = "x"; b = 2; a = "s"; print(a - 1);', "E403"),
    "cond": ("let a = 1; a = true; a = 5; if (a) { }", "E403"),
    "overflow": ("print(9223372036854775807 + 1);", "E408"),
    "overflow_mul": ("let a = 9223372036854775807; a = a; print(a * 2);", "E408"),
    "uncaught": ('throw "boom";', "E409"),
    "uninit_global": ("fn f() { return g; } print(f()); let g = 1;", "E404"),
    "stack": ("fn f(n) { return f(n + 1); } f(0);", "E405"),
    "steps": ("while (true) { }", "E406"),
    "conv": ('print(int("abc"));', "E412"),
    "pop_empty": ("pop([]);", "E413"),
    "and_nonbool": ("let a = 1; a = \"s\"; print(a && true);", "E403"),
}


class EngineEquivalence(unittest.TestCase):
    def test_programs_agree(self):
        for name, src in PROGRAMS.items():
            with self.subTest(name):
                results = all_engines(src)
                self.assertEqual(len(set(results)), 1, f"{name}: {results}")
                self.assertIsNone(results[0][1], f"{name}: {results[0]}")

    def test_errors_agree(self):
        lim = R.Limits(max_steps=100_000)
        for name, (src, code) in ERROR_PROGRAMS.items():
            with self.subTest(name):
                results = all_engines(src, lim)
                self.assertEqual([r[1] for r in results], [code] * 3, f"{name}: {results}")

    def test_samples_run_and_agree(self):
        for s in SAMPLES:
            res = compile_source(s["source"])
            if s.get("expects_error"):
                self.assertFalse(res.ok, s["id"]); continue
            with self.subTest(s["id"]):
                results = all_engines(s["source"])
                self.assertEqual(len(set(results)), 1)
                self.assertIsNone(results[0][1])

    def test_known_outputs(self):
        expected = {
            "arith": "7 2.5 5.0 1 -1 1 14 2.5 3\n",
            "short_circuit": "boom\nfalse true true\n",
            "eval_order": "2 11\n",
            "snapshot_args": "12 2\n",
            "try_break": "0\n1\ndone\n",
            "compound": "[1, 12, 12] 0.5\n",
            "shadowing": "3\n2\n1\n0\n1\n",
        }
        for name, out in expected.items():
            with self.subTest(name):
                self.assertEqual(all_engines(PROGRAMS[name])[0][0], out)

    def test_runtime_error_positions(self):
        _, err, _ = run("let a = 1;\nlet b = 0;\nprint(a / b);")
        self.assertEqual((err.code, err.line), ("E401", 3))


if __name__ == "__main__":
    unittest.main()
