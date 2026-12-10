import os
import re
import unittest
from compiler import runtime as R
from compiler.pipeline import compile_source, execute, run_pipeline, run_sandboxed, MAX_SOURCE_CHARS
from tests.helpers import run

ROOT = os.path.join(os.path.dirname(__file__), "..")


class LimitTests(unittest.TestCase):
    def test_infinite_loop_stopped_by_step_limit(self):
        for engine in ("vm", "interpreter"):
            _, err, _ = run("while (true) { }", engine, limits=R.Limits(max_steps=50_000))
            self.assertEqual(err.code, "E406", engine)

    def test_time_limit(self):
        for engine in ("vm", "interpreter"):
            _, err, _ = run("let i = 0; while (true) { i += 1; }", engine,
                            limits=R.Limits(max_steps=10 ** 9, max_time=0.2))
            self.assertEqual(err.code, "E407", engine)

    def test_call_depth_limit(self):
        src = "fn d(n) { if (n == 0) { return 0; } return 1 + d(n - 1); }"
        for engine in ("vm", "interpreter"):
            out, err, _ = run(src + "print(d(990));", engine, limits=R.Limits(max_steps=10 ** 7))
            self.assertIsNone(err); self.assertEqual(out, "990\n")
            _, err, _ = run(src + "print(d(1500));", engine, limits=R.Limits(max_steps=10 ** 7))
            self.assertEqual(err.code, "E405")

    def test_fatal_errors_not_catchable(self):
        _, err, _ = run("try { while (true) { } } catch (e) { print(e); }", "vm", limits=R.Limits(max_steps=5000))
        self.assertEqual(err.code, "E406")
        _, err, _ = run("try { while (true) { } } catch (e) { print(e); }", "interpreter", limits=R.Limits(max_steps=5000))
        self.assertEqual(err.code, "E406")

    def test_output_limit(self):
        _, err, _ = run('while (true) { print("spam spam spam"); }', "vm", limits=R.Limits(max_output_chars=500))
        self.assertEqual(err.code, "E410")

    def test_memory_limits(self):
        _, err, _ = run("let a = []; while (true) { push(a, 1); }", "vm", limits=R.Limits(max_collection_size=1000, max_steps=10 ** 7))
        self.assertEqual(err.code, "E411")
        _, err, _ = run('let s = "x"; while (true) { s = s + s; }', "interpreter", limits=R.Limits(max_collection_size=1000, max_steps=10 ** 7))
        self.assertEqual(err.code, "E411")

    def test_deeply_nested_source_does_not_crash(self):
        res = compile_source("let x = " + "(" * 5000 + "1" + ")" * 5000 + ";")
        self.assertTrue(res.ok or res.failed_stage)   # either compiles or reports cleanly

    def test_sandbox_big_stack_runs_deep_programs(self):
        src = "fn d(n) { if (n == 0) { return 0; } return 1 + d(n - 1); } print(d(900));"
        out = run_sandboxed(lambda: run_pipeline(src, "interpreter", artifacts=False))
        self.assertEqual(out["execution"]["output"], "900\n")

    def test_sandbox_hard_timeout(self):
        import time
        with self.assertRaises(TimeoutError):
            run_sandboxed(lambda: time.sleep(1), timeout=0.1)


class SecurityTests(unittest.TestCase):
    def test_no_eval_exec_or_host_access_in_compiler(self):
        banned = re.compile(r"(?<![\w.])(eval|exec|compile|__import__|open)\s*\(|subprocess|os\.system")
        for folder in ("compiler",):
            for name in os.listdir(os.path.join(ROOT, folder)):
                if name.endswith(".py"):
                    with open(os.path.join(ROOT, folder, name), encoding="utf-8") as fh:
                        text = fh.read()
                    # `compile_source`/`compile_response` are our own functions, not builtins
                    text = text.replace("compile_source(", "").replace("compile_response(", "")
                    self.assertIsNone(banned.search(text), f"{name} uses a banned call")

    def test_python_syntax_is_not_executable(self):
        res = compile_source('__import__("os").system("echo hacked");')
        self.assertFalse(res.ok)  # unknown function; nothing reaches the host
        res = compile_source('print(open("/etc/passwd"));')
        self.assertFalse(res.ok)

    def test_no_host_builtins_exposed(self):
        from compiler.runtime import BUILTIN_SIGS
        self.assertEqual(set(BUILTIN_SIGS), {"print", "len", "push", "pop", "str", "int", "float",
                                             "typeof", "abs", "sqrt", "floor", "min", "max"})

    def test_source_size_constant(self):
        self.assertEqual(MAX_SOURCE_CHARS, 50_000)


class TraceTests(unittest.TestCase):
    def test_trace_records_steps_and_variables(self):
        res = compile_source("let x = 1; x += 2; print(x);", False)
        info = execute(res, "vm", False, trace=True)
        tr = info["trace"]
        self.assertGreater(len(tr), 3)
        self.assertEqual(tr[0]["step"], 0)
        last = tr[-1]
        self.assertTrue(any(v["name"] == "x" and v["value"] == "3" for v in last["globals"]))
        self.assertIn("instr", tr[0]); self.assertIn("stack", tr[0])

    def test_trace_truncation(self):
        res = compile_source("let i = 0; while (i < 1000) { i += 1; }", False)
        info = execute(res, "vm", False, trace=True, trace_limit=50)
        self.assertEqual(len(info["trace"]), 50); self.assertTrue(info["trace_truncated"])
        self.assertIsNone(info["error"])


if __name__ == "__main__":
    unittest.main()
