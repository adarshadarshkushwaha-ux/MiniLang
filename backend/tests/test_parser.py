import unittest
from compiler import ast_nodes as A
from compiler.lexer import tokenize
from compiler.parser import parse


def p(src):
    toks, ld = tokenize(src)
    assert not ld, ld
    return parse(toks)


class ParserTests(unittest.TestCase):
    def test_precedence(self):
        prog, d = p("1 + 2 * 3;")
        e = prog.body[0].expr
        self.assertEqual((e.op, e.right.op), ("+", "*"))

    def test_left_assoc_and_parens(self):
        e = p("10 - 4 - 3;")[0].body[0].expr
        self.assertEqual(e.left.op, "-")
        e = p("(1 + 2) * 3;")[0].body[0].expr
        self.assertEqual((e.op, e.left.op), ("*", "+"))

    def test_logical_precedence(self):
        e = p("a || b && c;")[0].body[0].expr
        self.assertIsInstance(e, A.Logical); self.assertEqual(e.right.op, "&&")

    def test_assignment_right_assoc(self):
        e = p("a = b = 3;")[0].body[0].expr
        self.assertIsInstance(e.value, A.Assign)

    def test_function_and_call(self):
        prog, d = p("fn add(a, b) { return a + b; } add(1, 2);")
        self.assertEqual(d, [])
        self.assertEqual(prog.body[0].params, ["a", "b"])
        self.assertIsInstance(prog.body[1].expr, A.Call)

    def test_control_flow_forms(self):
        src = """for (let i = 0; i < 3; i += 1) { if (i == 1) { continue; } else if (i == 2) { break; } else { } }
                 while (true) { } try { throw 1; } catch (e) { } for (;;) { }"""
        prog, d = p(src)
        self.assertEqual(d, [])
        self.assertEqual([type(s).__name__ for s in prog.body], ["For", "While", "Try", "For"])

    def test_array_and_index(self):
        e = p("a[1][2];")[0].body[0].expr
        self.assertIsInstance(e, A.Index); self.assertIsInstance(e.obj, A.Index)
        self.assertEqual(len(p("[1, 2, 3];")[0].body[0].expr.elements), 3)

    def test_missing_semicolon_points_at_previous_token(self):
        _, d = p("let x = 5\nlet y = 6;")
        self.assertEqual(d[0].code, "E201"); self.assertEqual((d[0].line, d[0].col), (1, 10))

    def test_braces_required(self):
        _, d = p("if (x) print(1);")
        self.assertIn("braces", d[0].message)

    def test_nested_function_rejected(self):
        _, d = p("fn a() { fn b() { } }")
        self.assertEqual(d[0].code, "E203")

    def test_invalid_assignment_target(self):
        _, d = p("1 + 2 = 3;")
        self.assertEqual(d[0].code, "E202")

    def test_const_needs_initializer(self):
        _, d = p("const x;")
        self.assertEqual(d[0].code, "E201")

    def test_error_recovery_reports_multiple(self):
        _, d = p("let = 1;\nlet y = ;\nlet z = 3;")
        self.assertEqual(len(d), 2)

    def test_always_terminates_on_garbage(self):
        for src in ("}}}", "{{{{", ")", "let", "fn", "if (", "try {", "[1, 2", "a(", "))) ((("):
            p(src)   # must not hang or raise


if __name__ == "__main__":
    unittest.main()
