"""API tests - run only when fastapi + httpx are installed (pip install -r requirements.txt)."""
import os
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
    HAVE = True
except Exception:  # pragma: no cover
    HAVE = False


@unittest.skipUnless(HAVE, "fastapi/httpx not installed")
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        os.environ["MINILANG_DB"] = os.path.join(cls.tmp, "test.db")
        from api import storage
        storage.DB_PATH = os.environ["MINILANG_DB"]
        from main import app
        cls.c = TestClient(app)

    def test_health(self):
        self.assertEqual(self.c.get("/api/health").json()["status"], "ok")

    def test_run_success(self):
        r = self.c.post("/api/run", json={"source": 'print("hi", 1 + 2);'}).json()
        self.assertTrue(r["success"]); self.assertEqual(r["execution"]["output"], "hi 3\n")
        self.assertTrue(r["tokens"]); self.assertTrue(r["ast"]); self.assertTrue(r["ir"])

    def test_run_engines_agree(self):
        src = "fn f(n) { if (n < 2) { return n; } return f(n-1) + f(n-2); } print(f(12));"
        outs = {e: self.c.post("/api/run", json={"source": src, "engine": e}).json()["execution"]["output"]
                for e in ("vm", "interpreter")}
        self.assertEqual(outs["vm"], outs["interpreter"])

    def test_diagnostics_have_positions(self):
        r = self.c.post("/api/run", json={"source": "let x = ;"}).json()
        self.assertFalse(r["success"]); d = r["diagnostics"][0]
        self.assertEqual((d["line"], d["stage"]), (1, "parser"))

    def test_runtime_error_reported(self):
        r = self.c.post("/api/run", json={"source": "print(1 / 0);"}).json()
        self.assertEqual(r["execution"]["error"]["code"], "E401")

    def test_validation(self):
        self.assertEqual(self.c.post("/api/run", json={"source": "x" * 60000}).status_code, 422)
        self.assertEqual(self.c.post("/api/run", json={"source": "1;", "engine": "python"}).status_code, 422)
        self.assertEqual(self.c.post("/api/programs", json={"name": "a/b", "source": ""}).status_code, 422)

    def test_debug_trace(self):
        r = self.c.post("/api/debug", json={"source": "let a = 1; a += 1;"}).json()
        self.assertTrue(r["execution"]["trace"])

    def test_programs_crud(self):
        p = self.c.post("/api/programs", json={"name": "demo.ml", "source": "print(1);"}).json()
        self.assertEqual(self.c.get(f"/api/programs/{p['id']}").json()["source"], "print(1);")
        self.assertEqual(self.c.put(f"/api/programs/{p['id']}", json={"name": "demo.ml", "source": "print(2);"}).json()["source"], "print(2);")
        self.assertIn("demo.ml", [x["name"] for x in self.c.get("/api/programs").json()])
        self.assertEqual(self.c.delete(f"/api/programs/{p['id']}").status_code, 204)
        self.assertEqual(self.c.get(f"/api/programs/{p['id']}").status_code, 404)

    def test_samples(self):
        self.assertGreaterEqual(len(self.c.get("/api/samples").json()), 5)


if __name__ == "__main__":
    unittest.main()
