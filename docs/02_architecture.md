# System Architecture, Diagrams and Module Descriptions

Diagrams are written in Mermaid. They render on GitHub and in VS Code (Markdown Preview Mermaid Support),
and can be exported as images from <https://mermaid.live> for the project report.

## 1. Compiler pipeline

```mermaid
flowchart LR
    SRC[Source code] --> LEX[Lexer<br/>lexer.py]
    LEX -->|tokens| PAR[Parser<br/>parser.py]
    PAR -->|AST| SEM[Semantic analyzer<br/>semantic.py + symbol_table.py]
    SEM -->|annotated AST| IR[IR generator<br/>ir_generator.py]
    IR -->|three-address code| OPT[Optimizer<br/>optimizer.py]
    OPT -->|optimized TAC| LNK[Linker / bytecode<br/>virtual_machine.py]
    LNK --> VM[Virtual machine]
    SEM -.->|annotated AST| INT[Tree-walking interpreter<br/>interpreter.py]
    VM --> OUT[Output + trace]
    INT --> OUT
    RT[runtime.py<br/>operators, builtins, limits] -.-> VM
    RT -.-> INT
```

Each stage is an independent module; `pipeline.py` only wires them. Syntax errors stop the pipeline before semantic analysis,
and semantic errors stop it before code generation. Both execution engines share `runtime.py`, so operator semantics,
built-ins and resource limits cannot diverge.

## 2. Deployment / system architecture

```mermaid
flowchart TB
    subgraph Browser
        UI[React + Vite + Tailwind]
        MON[Monaco editor]
        RF[React Flow AST view]
        UI --- MON
        UI --- RF
    end
    subgraph Backend[FastAPI backend]
        API[REST routes + Pydantic validation]
        SBX[Sandbox: worker thread, limits]
        CMP[Compiler package]
        DB[(SQLite: saved programs)]
        API --> SBX --> CMP
        API --> DB
    end
    UI <-->|JSON over HTTP /api| API
```

## 3. Data flow diagrams

**Level 0 (context diagram)**

```mermaid
flowchart LR
    U([Student / user]) -->|source code, run and debug requests| P((MiniLang IDE system))
    P -->|output, diagnostics, AST, tokens, IR, trace| U
    P <-->|save / load programs| D[(Program store)]
```

**Level 1**

```mermaid
flowchart TB
    U([User]) -->|source| P1[1.0 Edit code]
    P1 -->|source text| P2[2.0 Compile<br/>lex, parse, analyze, IR, optimize]
    P2 -->|diagnostics| U
    P2 -->|tokens, AST, IR| P4[4.0 Visualize]
    P2 -->|IR / AST| P3[3.0 Execute<br/>VM or interpreter]
    P3 -->|output, variables, trace| P4
    P3 -->|runtime errors| U
    P4 -->|panels| U
    P1 <-->|programs| D[(D1 Saved programs)]
```

## 4. UML diagrams

**Use cases**

```mermaid
flowchart LR
    A([User])
    A --- UC1(Write code)
    A --- UC2(Run program)
    A --- UC3(Debug step by step)
    A --- UC4(Inspect tokens / AST / IR)
    A --- UC5(View diagnostics)
    A --- UC6(Save and load programs)
    A --- UC7(Open sample programs)
    A --- UC8(Switch theme / engine / optimizer)
```

**Class diagram (compiler core)**

```mermaid
classDiagram
    class Lexer { +tokenize() }
    class Parser { +parse() }
    class Node
    class Program
    class FnDecl
    class Expr
    Node <|-- Program
    Node <|-- FnDecl
    Node <|-- Expr
    class Resolver { +run() }
    class TypeChecker { +run() }
    class SymbolTable { +declare() +lookup() +push() +pop() }
    class IRGenerator { +generate() }
    class IRProgram
    class Optimizer { +optimize(IRProgram) }
    class VirtualMachine { +run() }
    class Interpreter { +run() }
    class Context
    Lexer --> Parser : tokens
    Parser --> Program
    Resolver --> SymbolTable
    TypeChecker --> Node : annotates
    IRGenerator --> IRProgram
    Optimizer --> IRProgram
    VirtualMachine --> IRProgram
    VirtualMachine --> Context
    Interpreter --> Program
    Interpreter --> Context
```

**Sequence: Run**

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React IDE
    participant API as FastAPI
    participant SB as Sandbox thread
    participant C as Compiler
    U->>FE: press Run
    FE->>API: POST /api/run {source, engine, optimize}
    API->>API: Pydantic validation
    API->>SB: run_pipeline()
    SB->>C: lex, parse, analyze, IR, optimize
    C-->>SB: diagnostics + artifacts
    SB->>C: execute on VM or interpreter (limits enforced)
    C-->>SB: output, variables, error
    SB-->>API: result
    API-->>FE: JSON
    FE-->>U: console, problems, AST, IR panels
```

**Sequence: Debug**

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React IDE
    participant API as FastAPI
    U->>FE: press Debug
    FE->>API: POST /api/debug
    API-->>FE: trace list (one snapshot per instruction)
    loop Step / Next line / Back / Continue
        U->>FE: step command
        FE->>FE: move index in trace, highlight line, show variables
    end
```

## 5. ER diagram (saved programs)

The default build stores programs in SQLite with a single table. The commented extension adds user accounts for a PostgreSQL deployment.

```mermaid
erDiagram
    PROGRAM {
        int id PK
        string name UK
        text source
        string updated_at
    }
    USER ||--o{ PROGRAM : owns
    USER {
        int id PK
        string email UK
        string password_hash
    }
```

`USER` is the planned extension (future scope); the current build implements `PROGRAM` only.

## 6. Module descriptions

| Module | Responsibility |
|---|---|
| `tokens.py` | Token types, keyword table, token categories |
| `lexer.py` | Character scanner; reports E1xx errors with line and column; recovers and keeps scanning |
| `ast_nodes.py` | Dataclass AST nodes; `ast_to_dict` converts to JSON for the visualizer |
| `parser.py` | Recursive-descent parser for the EBNF grammar; panic-mode error recovery reports several syntax errors at once |
| `symbol_table.py` | Nested scopes, unique names for shadowed variables |
| `semantic.py` | `Resolver` (scopes, const, arity, placement, warnings) and `TypeChecker` (fixpoint type inference, static type errors) |
| `runtime.py` | Value semantics, operators, built-ins, limits, execution context shared by both engines |
| `interpreter.py` | Reference tree-walking interpreter |
| `ir_generator.py` | AST to three-address code; preserves left-to-right evaluation order |
| `optimizer.py` | Constant folding and propagation, constant-branch folding, unreachable-code and dead-assignment elimination |
| `virtual_machine.py` | Links labels into a bytecode listing; stack-frame VM with exception handlers and instruction tracing |
| `pipeline.py` | Orchestration, response building, big-stack sandbox thread |
| `api/` | FastAPI routes, Pydantic schemas, SQLite storage, sample programs |

## 7. REST API

| Method and path | Purpose |
|---|---|
| `GET /api/health`, `GET /api/limits` | status, execution limits |
| `POST /api/tokenize` | tokens + lexical diagnostics |
| `POST /api/compile` | tokens, AST, symbols, TAC (raw and optimized), bytecode, diagnostics |
| `POST /api/run` | compile + execute (`engine`: `vm` or `interpreter`, `optimize`) |
| `POST /api/debug` | execute on the VM with an instruction trace |
| `GET /api/samples` | sample programs |
| `GET/POST /api/programs`, `GET/PUT/DELETE /api/programs/{id}` | saved programs |

Interactive documentation is generated by FastAPI at `http://localhost:8000/docs`.

## 8. Security model

* No `eval`, `exec`, `compile` or `open` anywhere in the compiler package (enforced by a unit test). MiniLang programs are interpreted data; they never become Python code.
* The language exposes no file, network, process or environment access; the built-in set is fixed (also tested).
* Resource limits (steps, time, call depth, output, collection size, source size) are enforced cooperatively inside both engines, and each request runs in a worker thread with a hard timeout.
* All request bodies are validated by Pydantic (types, lengths, allowed engine names, program-name characters).
* Limitation to state honestly in the viva: limits are in-process. For a public deployment run the backend in a container with CPU and memory quotas.
