# MiniLang

A custom programming language built from scratch (lexer, recursive-descent parser, AST, semantic analyzer with
symbol table and static type inference, three-address-code generator, optimizer, tree-walking interpreter and bytecode VM)
with a FastAPI backend and a React web IDE (Monaco editor, React Flow AST viewer, step debugger).

```
let x = 10;
fn add(a, b) { return a + b; }
if (add(x, 20) > 20) { print("Success"); } else { print("Failed"); }
```

## Quick start

Requirements: Python 3.10+, Node.js 18+.

**1. Backend** (terminal 1)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API docs: <http://localhost:8000/docs>

**2. Frontend** (terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Press **Run** (Ctrl/Cmd + Enter), **Debug** to step through execution, **Save** (Ctrl/Cmd + S) to keep a program.

**3. Tests**

```bash
cd backend
python -m unittest discover -s tests -t .      # or: pytest
```

The compiler tests need only the Python standard library; `tests/test_api.py` runs when `fastapi` and `httpx` are installed.

## Project layout

```
minilang/
  backend/
    compiler/   tokens, lexer, ast_nodes, parser, symbol_table, semantic, runtime,
                interpreter, ir_generator, optimizer, virtual_machine, pipeline
    api/        routes, schemas, storage (SQLite), samples
    tests/      unit tests for every stage, engine equivalence, limits, security, API
    main.py     FastAPI app
  frontend/src/
    editor/ (Monaco + MiniLang language)   visualizer/ (React Flow AST)
    panels/ (console, problems, tokens, IR, variables, trace)   components/   services/
  docs/         language spec, architecture + diagrams, project report
```

## IDE features

Dark and light themes, MiniLang syntax highlighting, line numbers, auto-indent, live diagnostics (squiggles and Problems tab),
Run and Clear, execution time and step count, sample programs, save/load, AST graph, token table, three-address code (raw and
optimized), bytecode, optimizer statistics, variable inspector, step debugger (step, next line, back, continue) and execution trace.

## Security

No `eval`/`exec`; MiniLang is interpreted, never translated to Python. No file, network or process access from the language.
Enforced limits: 2M steps, 5 s, call depth 1000, 100k output characters, 1M elements per array or string, 50k source characters.
See `docs/02_architecture.md` for the model and its limits.

## Documentation

`docs/01_language_specification.md`, `docs/02_architecture.md` (pipeline, DFD, UML, ER, modules, API), `docs/03_project_report.md`
(abstract through references, test plan, screenshots checklist).
# MiniLang
