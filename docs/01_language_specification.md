# MiniLang Language Specification (v1.0)

MiniLang is a small, statically checked, dynamically typed, block-structured language.
This document is the contract implemented by the lexer, parser, semantic analyzer, tree-walking
interpreter and bytecode VM. All engines must produce identical results (verified by `tests/test_engines.py`).

## 1. Design summary

| Aspect | Decision |
|---|---|
| Typing | Dynamic at run time, with static checks wherever types can be inferred (gradual) |
| Statements | End with `;`. Braces `{ }` are mandatory for `if`, `else`, `while`, `for`, `try`, `fn` |
| Scope | Lexical, block level. Shadowing allowed in inner scopes; redeclaration in the same scope is an error |
| Functions | Declared at top level only, hoisted (mutual recursion works), not first-class, no closures |
| Memory model | Arrays are reference types; all other values are immutable |
| Errors | Lexical, syntax, semantic (compile time), runtime (catchable with `try/catch`, except resource limits) |

## 2. Lexical structure

* Whitespace is ignored. Comments: `// line` and `/* block */` (block comments do not nest).
* Identifiers: `[A-Za-z_][A-Za-z0-9_]*`, case sensitive.
* Keywords: `let const fn return if else while for break continue true false null try catch throw`.
* Integer literals: digits only, at most 2^63 - 1. Float literals: digits on both sides of `.` (`3.14`; `.5` and `5.` are errors).
* String literals: double quoted, one line, escapes `\n \t \\ \"`.
* Operators: `+ - * / % == != < <= > >= && || ! = += -= *= /= %=`. Punctuation: `( ) { } [ ] , ;`.

## 3. Types

| Type | Example | Notes |
|---|---|---|
| `int` | `42` | 64-bit signed; overflow is runtime error E408 |
| `float` | `3.14` | IEEE 754 double |
| `bool` | `true` | |
| `string` | `"hi"` | immutable; `s[i]` yields a one-character string |
| `array` | `[1, "a", true]` | mixed element types, zero-based, mutable, passed by reference |
| `null` | `null` | default value of `let x;` and of functions without `return` |

`int` is converted to `float` implicitly in arithmetic and comparison only. All other conversions use `int()`, `float()`, `str()`.

## 4. Operators

| Level | Operators | Associativity |
|---|---|---|
| 1 | call `()`, index `[]` | left |
| 2 | unary `!` `-` | right |
| 3 | `*` `/` `%` | left |
| 4 | `+` `-` | left |
| 5 | `<` `<=` `>` `>=` | left |
| 6 | `==` `!=` | left |
| 7 | `&&` | left |
| 8 | `\|\|` | left |
| 9 | `=` `+=` `-=` `*=` `/=` `%=` | right |

* `+` adds numbers or concatenates two strings; mixing a string and a number is an error (use `str()`).
* `/` is always true division and returns `float` (`10 / 4` is `2.5`, `10 / 2` is `5.0`). Division or modulo by zero is E401.
* `%` accepts `int` operands only; the result takes the sign of the dividend (`-7 % 3` is `-1`).
* Relational operators accept two numbers or two strings (lexicographic order).
* `==` and `!=` never raise errors: values of different types are unequal (except `int`/`float`, compared numerically); arrays compare structurally.
* `&&` and `||` require `bool` operands and short-circuit. `if`, `while` and `for` conditions must be `bool` (no truthiness).
* Assignment is an expression. The target must be a variable or an array element; `const` variables cannot be assigned.
* Operands are evaluated left to right in every engine (including call arguments and compound assignments).

## 5. Statements

`let x = e;` `let x;` `const c = e;` expression statement, `if/else if/else`, `while`, C-style `for (init; cond; step)`
(any part may be empty), `return`, `break`, `continue`, `throw e;`, `try { } catch (e) { }`, bare blocks.

* Functions: `fn name(a, b) { ... }`; argument count must match. Parameters share the function body's scope. Recursion limit: 1000 frames (E405).
* Functions may read and write global variables. Reading a global before it has been initialised is E404.
* `throw` accepts any value. `catch` receives thrown values unchanged and runtime errors as a message string.
  Resource-limit errors (E405, E406, E407, E410, E411) cannot be caught.

## 6. Built-in functions

| Function | Result |
|---|---|
| `print(a, b, ...)` | prints arguments separated by a space and a newline |
| `len(x)` | length of a string or array |
| `push(arr, v)` / `pop(arr)` | append / remove and return last element |
| `str(x)`, `int(x)`, `float(x)` | conversions (`int(3.9)` is `3`, `int("12")` is `12`) |
| `typeof(x)` | `"int"`, `"float"`, `"bool"`, `"string"`, `"array"`, `"null"` |
| `abs`, `sqrt`, `floor`, `min`, `max` | numeric helpers (`floor` returns `int`, `sqrt` returns `float`) |

Printing: floats always show a decimal point (`5.0`); a bare string prints raw; strings inside arrays print quoted.

## 7. Grammar (EBNF)

```ebnf
program      = { fnDecl | declaration } EOF ;
fnDecl       = "fn" IDENT "(" [ params ] ")" block ;
params       = IDENT { "," IDENT } ;
declaration  = varDecl | statement ;
varDecl      = "let" IDENT [ "=" expression ] ";"
             | "const" IDENT "=" expression ";" ;
statement    = exprStmt | ifStmt | whileStmt | forStmt | returnStmt | breakStmt
             | continueStmt | tryStmt | throwStmt | block ;
block        = "{" { declaration } "}" ;
exprStmt     = expression ";" ;
ifStmt       = "if" "(" expression ")" block [ "else" ( ifStmt | block ) ] ;
whileStmt    = "while" "(" expression ")" block ;
forStmt      = "for" "(" ( varDecl | exprStmt | ";" ) [ expression ] ";" [ expression ] ")" block ;
returnStmt   = "return" [ expression ] ";" ;
breakStmt    = "break" ";" ;
continueStmt = "continue" ";" ;
tryStmt      = "try" block "catch" "(" IDENT ")" block ;
throwStmt    = "throw" expression ";" ;
expression   = assignment ;
assignment   = logicOr [ assignOp assignment ] ;
assignOp     = "=" | "+=" | "-=" | "*=" | "/=" | "%=" ;
logicOr      = logicAnd { "||" logicAnd } ;
logicAnd     = equality { "&&" equality } ;
equality     = comparison { ( "==" | "!=" ) comparison } ;
comparison   = term { ( "<" | "<=" | ">" | ">=" ) term } ;
term         = factor { ( "+" | "-" ) factor } ;
factor       = unary { ( "*" | "/" | "%" ) unary } ;
unary        = ( "!" | "-" ) unary | postfix ;
postfix      = primary { "(" [ arguments ] ")" | "[" expression "]" } ;
primary      = INT | FLOAT | STRING | "true" | "false" | "null" | IDENT | "(" expression ")" | arrayLit ;
arrayLit     = "[" [ arguments ] "]" ;
arguments    = expression { "," expression } ;
```

Rules enforced outside the grammar: assignment targets must be a variable or index expression (E202);
`fn` only at top level (E203); callee must be an identifier (E206); `return` only in functions (E306);
`break`/`continue` only in loops (E307).

## 8. Diagnostic codes

| Code | Stage | Meaning |
|---|---|---|
| E101-E106 | lexical | unexpected character, unterminated string, bad escape, unterminated comment, malformed number, integer out of range |
| E201-E207 | syntax | expected token, invalid assignment target, nested function, expected expression, bad callee, nesting too deep |
| E301-E313 | semantic | undefined name, redeclaration, const assignment, wrong arity, type error, misplaced return/break, not callable, non-bool condition, bad index, builtin redefinition, function used as value |
| E401-E413 | runtime | division by zero, index out of bounds, type error, uninitialised variable, stack overflow, step limit, time limit, integer overflow, uncaught exception, output limit, memory limit, conversion error, pop from empty array |
| W101-W102 | warning | unused variable, unreachable code |

## 9. Execution limits (secure execution)

| Limit | Default |
|---|---|
| Executed steps | 2,000,000 |
| Wall-clock time | 5 s (plus a 10 s hard backstop in the API worker thread) |
| Call depth | 1000 |
| Output size | 100,000 characters |
| Array / string size | 1,000,000 elements / characters |
| Source size | 50,000 characters |
