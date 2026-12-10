import unittest
from tests.helpers import codes


class SemanticTests(unittest.TestCase):
    def test_clean_program(self):
        self.assertEqual(codes("let x = 1; print(x);"), [])

    def test_undefined_variable(self):
        self.assertIn("E301", codes("print(y);"))

    def test_redeclaration_same_scope_only(self):
        self.assertIn("E302", codes("let a = 1; let a = 2; print(a);"))
        self.assertNotIn("E302", codes("let a = 1; { let a = 2; print(a); } print(a);"))

    def test_const_reassignment(self):
        self.assertIn("E303", codes("const c = 1; c = 2;"))
        self.assertIn("E303", codes("const c = 1; c += 2;"))

    def test_arity(self):
        self.assertIn("E304", codes("fn f(a, b) { return a; } f(1);"))
        self.assertIn("E304", codes("print(len());"))
        self.assertIn("E304", codes("let a = len(1, 2);"))

    def test_static_type_errors(self):
        self.assertIn("E305", codes('let a = "x" - 1; print(a);'))
        self.assertIn("E305", codes("let a = 1 && true; print(a);"))
        self.assertIn("E305", codes("let a = !5; print(a);"))
        self.assertIn("E305", codes("print(len(5));"))
        self.assertIn("E305", codes("print(5 % 2.5);"))

    def test_static_types_are_not_overeager(self):
        # reassigned variable is typed `any`, so no false positive
        self.assertEqual(codes('let x = 1; x = "s"; print(x + "t");'), [])
        self.assertEqual(codes("fn f(a) { return a + 1; } print(f(1));"), [])
        self.assertEqual(codes('let i = 0; i += 1; print(i - 1);'), [])
        self.assertEqual(codes("let a = 1; print(a + 2.5, 7 / 2);"), [])

    def test_return_break_continue_placement(self):
        self.assertIn("E306", codes("return 1;"))
        self.assertIn("E307", codes("break;"))
        self.assertIn("E307", codes("if (true) { continue; }"))
        self.assertNotIn("E307", codes("while (true) { if (true) { break; } }"))

    def test_calls(self):
        self.assertIn("E308", codes("nope();"))
        self.assertIn("E308", codes("let x = 1; x();"))
        self.assertIn("E313", codes("fn f() { } let g = f;"))
        self.assertIn("E313", codes("let g = print;"))

    def test_function_declaration_rules(self):
        self.assertIn("E311", codes("fn print() { }"))
        self.assertIn("E302", codes("fn f() { } fn f() { }"))
        self.assertIn("E302", codes("fn f(a, a) { return a; }"))

    def test_condition_must_be_bool(self):
        self.assertIn("E309", codes('if ("x") { }'))
        self.assertIn("E309", codes("while (1) { }"))

    def test_index_rules(self):
        self.assertIn("E310", codes('let s = "ab"; s[0] = "c";'))
        self.assertIn("E310", codes("let n = 5; print(n[0]);"))
        self.assertIn("E310", codes('let a = [1]; print(a["x"]);'))

    def test_warnings(self):
        self.assertIn("W101", codes("let unused = 1;"))
        self.assertIn("W102", codes("fn f() { return 1; print(2); } print(f());"))

    def test_functions_see_later_globals_and_hoisting(self):
        self.assertEqual(codes("fn a() { return b(); } fn b() { return g; } let g = 1; print(a());"), [])

    def test_top_level_use_before_declaration(self):
        self.assertIn("E301", codes("print(z); let z = 1;"))

    def test_catch_variable_scoped(self):
        self.assertIn("E301", codes("try { throw 1; } catch (e) { } print(e);"))


if __name__ == "__main__":
    unittest.main()
