"""Sample programs shown in the IDE sidebar. Every sample is executed by the test-suite."""

SAMPLES = [
    {"id": "hello", "name": "01_hello_world.ml", "description": "Variables, functions, if/else",
     "source": '''// Hello MiniLang: the program from the project brief
let x = 10;
let y = 20;

fn add(a, b) {
    return a + b;
}

let result = add(x, y);

if (result > 20) {
    print("Success");
} else {
    print("Failed");
}
'''},
    {"id": "factorial", "name": "02_recursion.ml", "description": "Recursion",
     "source": '''fn factorial(n) {
    if (n <= 1) { return 1; }
    return n * factorial(n - 1);
}

fn fib(n) {
    if (n < 2) { return n; }
    return fib(n - 1) + fib(n - 2);
}

print("5! =", factorial(5));
print("fib(15) =", fib(15));
'''},
    {"id": "arrays", "name": "03_arrays.ml", "description": "Arrays and for loops",
     "source": '''let fibs = [0, 1];
for (let i = 2; i < 10; i += 1) {
    push(fibs, fibs[i - 1] + fibs[i - 2]);
}
print(fibs);
print("length:", len(fibs), "last:", pop(fibs));
'''},
    {"id": "bubble", "name": "04_bubble_sort.ml", "description": "Nested loops and array mutation",
     "source": '''fn bubbleSort(arr) {
    let n = len(arr);
    for (let i = 0; i < n - 1; i += 1) {
        for (let j = 0; j < n - i - 1; j += 1) {
            if (arr[j] > arr[j + 1]) {
                let tmp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = tmp;
            }
        }
    }
    return arr;
}

print(bubbleSort([64, 34, 25, 12, 22, 11, 90]));
'''},
    {"id": "errors", "name": "05_error_handling.ml", "description": "try / catch / throw",
     "source": '''fn safeDivide(a, b) {
    if (b == 0) { throw "Division by zero"; }
    return a / b;
}

try {
    print(safeDivide(10, 2));
    print(safeDivide(1, 0));
} catch (e) {
    print("Caught:", e);
}

// runtime errors are catchable too
try {
    let items = [1, 2, 3];
    print(items[10]);
} catch (err) {
    print("Caught:", err);
}
'''},
    {"id": "scopes", "name": "06_scopes.ml", "description": "Nested scopes and shadowing",
     "source": '''let x = 1;
{
    let x = 2;
    {
        let x = 3;
        print("inner", x);
    }
    print("middle", x);
}
print("outer", x);

const LIMIT = 3;
let total = 0;
let i = 0;
while (i < LIMIT) {
    total += i * 2;
    i += 1;
}
print("total", total);
'''},
    {"id": "primes", "name": "07_primes.ml", "description": "Sieve-style prime search",
     "source": '''fn isPrime(n) {
    if (n < 2) { return false; }
    for (let d = 2; d * d <= n; d += 1) {
        if (n % d == 0) { return false; }
    }
    return true;
}

let primes = [];
for (let n = 2; n < 50; n += 1) {
    if (isPrime(n)) { push(primes, n); }
}
print(primes);
'''},
    {"id": "strings", "name": "08_strings.ml", "description": "Strings and type conversion",
     "source": '''let word = "MiniLang";
let reversed = "";
for (let i = len(word) - 1; i >= 0; i -= 1) {
    reversed += word[i];
}
print(word, "reversed is", reversed);
print("answer: " + str(6 * 7), typeof(3.5), typeof([1]), int("42") + 1);
'''},
    {"id": "optimizer", "name": "09_optimizer_demo.ml", "description": "Constant folding and dead code",
     "source": '''// Open the Intermediate Code tab: compare raw vs optimized output
let seconds = 60 * 60 * 24;
let flag = 2 + 3 > 4;

if (false) {
    print("this branch is removed");
}

fn demo() {
    return 7 * 6;
    print("unreachable");
}

print(seconds, flag, demo());
'''},
    {"id": "semantic_error", "name": "10_semantic_error.ml", "description": "Shows compile-time diagnostics",
     "expects_error": True,
     "source": '''let count = 5;
const PI = 3.14;
PI = 3;
print(total);
let label = "n" - 1;
'''},
]
