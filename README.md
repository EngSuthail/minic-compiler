# MiniC Compiler

A compiler for **MiniC**, a small C-like language, built step by step in Python for the CO521/CO5040 Compilers course at the University of Peradeniya (2026/27).

The compiler grows one stage per take-home, from reading source text to running programs on a virtual machine.

## Stages

| Stage | What it does | Status |
|---|---|---|
| 1. Text to structure | Lexer (characters → tokens) and recursive-descent parser (tokens → AST) | 🚧 In progress |
| 2. Meaning and representation | Type checker and IR generator | ⏳ Not started |
| 3. Analysis | Dataflow analysis on the IR | ⏳ Not started |
| 4. Optimisation | Optimisation passes | ⏳ Not started |
| 5. Running programs | Bytecode and a stack virtual machine | ⏳ Not started |

## The MiniC language

MiniC is statically typed, with `int`, `bool` and `void`, functions, `if`/`else`, `while`, `return` and `print`.

```c
int sum(int n) {
    int total = 0;
    while (n > 0) {
        total = total + n;
        n = n - 1;
    }
    return total;
}

void main() {
    print(sum(10));      /* prints 55 */
}
```

## Project layout

```
minic/            the compiler (written by hand)
  lexer.py        stage 1: characters → tokens
  parser.py       stage 1: tokens → abstract syntax tree
tests/
  cases/          sample tests from the course
  mine/           my own tests, written before the code
  run_tests.py    test harness
ai/               AI-written version, kept only for comparison
```

## How to run

Requires Python 3.9 or later. Nothing to install.

```bash
# Print the tokens of a program
python3 -m minic tokens program.mc

# Print the abstract syntax tree
python3 -m minic parse program.mc

# Run all tests
python3 tests/run_tests.py tests/cases tests/mine
```

## How it is built

- **Tests first.** Each test is an input program (`.mc`) and its expected output (`.tokens` or `.ast`), worked out by hand from the language specification before any code was written.
- **Lexer.** Follows two rules: maximal munch (take the longest match), then keyword priority. Tracks line numbers for error messages.
- **Parser.** Recursive descent: one function per grammar rule. Operator precedence and associativity come from the shape of the grammar, not from a precedence table.

## Progress log

- **Stage 1:** lexer test suite written (15 tests covering maximal munch, keywords, two-character operators, comments, errors and line numbers).