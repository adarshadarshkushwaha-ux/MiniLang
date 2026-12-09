# MiniLang: A Custom Programming Language Compiler and Interpreter with Interactive Web IDE

## Abstract

MiniLang is a small programming language built from scratch together with the tools around it: a lexer, a recursive-descent parser,
a semantic analyzer with a symbol table and static type inference, a three-address-code generator, an optimizer, a tree-walking
interpreter and a bytecode virtual machine. A FastAPI service exposes the compiler over REST, and a React web IDE (Monaco editor,
React Flow syntax-tree viewer) lets users write, run, debug and inspect programs, including tokens, syntax tree, intermediate code,
variables and an execution trace. The project demonstrates every classical compiler phase in one working, tested system.

## Problem statement

Compiler construction is usually taught through theory and small disconnected exercises, so students rarely see how the phases fit
together or how a program flows through them. Existing online IDEs execute mainstream languages and hide the internals. There is
no simple, transparent environment where a learner can type a program and watch it being tokenized, parsed, checked, optimized and executed.

## Objectives

1. Design a complete small language with its own syntax, grammar and semantics.
2. Implement each compiler phase as an independent, tested module.
3. Provide two execution engines (interpreter and bytecode VM) with provably identical behaviour.
4. Expose the compiler through a validated REST API.
5. Build a professional web IDE with diagnostics, debugging and visualization of every compiler artifact.
6. Execute untrusted programs safely with enforced resource limits.

## Existing system

Online compilers and playgrounds (for example for Python, Java or JavaScript) run programs on a server but treat the compiler as a
black box. Teaching tools exist for individual phases (parser generators, AST explorers) but are separate, language-specific and
do not cover semantic analysis, intermediate code, optimization and execution together. Running arbitrary user code with `eval`
on a server is also a well-known security risk.

## Proposed system

MiniLang plus its web IDE. A custom language keeps every phase small enough to read and test. All artifacts of every phase are
returned to the browser and drawn live: squiggles for diagnostics, a graph for the AST, tables for tokens, listings for three-address
code and bytecode, and a step debugger driven by a recorded instruction trace. Programs never run as Python code, so there is no
host access; both engines enforce step, time, depth, output and memory limits.

## Software and hardware requirements

| Item | Requirement |
|---|---|
| Hardware | Any laptop with 4 GB RAM (8 GB recommended), dual-core CPU |
| OS | Windows 10+, macOS 12+, or Linux |
| Backend | Python 3.10 or newer, FastAPI, Uvicorn, Pydantic v2 |
| Frontend | Node.js 18 or newer, npm, React 18, Vite 5, Tailwind CSS 3, Monaco Editor, React Flow (`@xyflow/react`) |
| Browser | Current Chrome, Edge, Firefox or Safari |
| Database | SQLite (bundled with Python); PostgreSQL optional for the user-accounts extension |
| Tools | VS Code, Git |

## System architecture, DFD, UML and ER diagrams

See `02_architecture.md` (pipeline, deployment diagram, DFD level 0 and 1, use case, class and sequence diagrams, ER diagram).

## Module description

See the module table in `02_architecture.md` and the language reference in `01_language_specification.md`.

## Testing documentation

Run from `backend/`: `python -m unittest discover -s tests -t .` (or `pytest`). API tests run when `fastapi` and `httpx` are installed.

| Area | File | What is verified |
|---|---|---|
| Lexer | `test_lexer.py` | keywords, operators, positions, comments, escapes; E101-E106 errors; multiple errors collected |
| Parser | `test_parser.py` | precedence and associativity, every statement form, recovery after errors, termination on garbage input |
| Semantic | `test_semantic.py` | undefined names, redeclaration, const, arity, static type errors, no false positives, placement rules, warnings |
| Engines | `test_engines.py` | 28 programs and 15 error programs give identical output or error code on interpreter, VM and optimized VM; every sample program |
| Optimizer | `test_optimizer.py` | folding, branch removal, unreachable code, errors not folded away, original IR untouched |
| Limits and security | `test_limits_and_security.py` | step, time, depth, output and memory limits; fatal errors not catchable; no eval/exec; fixed built-in set; trace recording |
| API | `test_api.py` | health, run, engine agreement, diagnostics, validation (422), debug trace, CRUD, samples |

Manual test cases for the viva:

| # | Input | Expected result |
|---|---|---|
| 1 | Sample 01 | Console prints `Success` |
| 2 | `print(1 / 0);` | E401 shown in Console and Problems, line and column correct |
| 3 | `let x = ;` | Syntax error E204 with squiggle under the `;` while typing |
| 4 | `const c = 1; c = 2;` | E303 semantic error |
| 5 | `while (true) { }` | E406 step limit reached within a second |
| 6 | Sample 09 with Optimize on/off | Fewer instructions in the optimized listing, same output |
| 7 | Debug sample 02, press Step | Line highlight moves, variables update, call stack grows on recursion |
| 8 | Switch engine to Interpreter | Identical output |

## Results and screenshots checklist

- [ ] IDE overview in dark theme (editor, explorer, console, right panel)
- [ ] IDE in light theme
- [ ] Syntax highlighting and line numbers
- [ ] Successful run with console output and execution time
- [ ] Syntax error with squiggle and Problems tab
- [ ] Semantic error list (undefined variable, const assignment, type error)
- [ ] Runtime error (division by zero) with line and column
- [ ] Tokens tab
- [ ] Syntax tree (React Flow) for sample 03
- [ ] Three-address code, raw versus optimized (sample 09)
- [ ] Bytecode listing
- [ ] Optimizer statistics
- [ ] Debugger paused mid-program with Variables tab and call stack
- [ ] Trace tab
- [ ] Step-limit error for an infinite loop
- [ ] Save / load a program from the explorer
- [ ] `unittest` output showing all tests passing
- [ ] FastAPI docs page at `/docs`

## Future scope

First-class functions and closures; classes or structs; a standard library for strings and maps; static type annotations;
register-based bytecode and a real garbage-collected heap; graph-based optimizations (SSA, common-subexpression elimination);
source maps for stepping at expression level; user accounts and sharing on PostgreSQL; sandboxing the backend in containers
with kernel-enforced limits; WebAssembly build so the compiler can run entirely in the browser; Language Server Protocol support.

## Conclusion

MiniLang shows the whole compilation process in one small, working system. Every phase is separated, tested and visible in the
IDE, two engines agree on all test programs, and untrusted code is contained by explicit limits. The project meets its objectives
and provides a base for further language-design and tooling work.

## References

1. A. V. Aho, M. S. Lam, R. Sethi, J. D. Ullman, *Compilers: Principles, Techniques, and Tools*, 2nd ed., Pearson, 2006.
2. R. Nystrom, *Crafting Interpreters*, Genever Benning, 2021. <https://craftinginterpreters.com>
3. K. D. Cooper, L. Torczon, *Engineering a Compiler*, 3rd ed., Morgan Kaufmann, 2022.
4. FastAPI documentation. <https://fastapi.tiangolo.com>
5. Pydantic documentation. <https://docs.pydantic.dev>
6. React documentation. <https://react.dev>
7. Monaco Editor and `@monaco-editor/react`. <https://microsoft.github.io/monaco-editor/>
8. React Flow (`@xyflow/react`). <https://reactflow.dev>
9. Vite documentation. <https://vitejs.dev>
10. Tailwind CSS documentation. <https://tailwindcss.com>
