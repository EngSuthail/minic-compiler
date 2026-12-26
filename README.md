# MiniC Compiler

A compiler for **MiniC**, a small C-like language, built step by step in Python for the CO521/CO5040 Compilers course at the University of Peradeniya (2026/27).

The compiler grows one stage per take-home, from reading source text to running programs on a virtual machine.

## Stages

| Stage | What it does | Status |
|---|---|---|
| 1. Text to structure | Lexer (characters → tokens) and recursive-descent parser (tokens → AST) | ✅ Complete |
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

Running the parser on `int f() { return 1 + 2 * 3; }` prints its abstract syntax tree:

```
(program (func int f (params) (block (return (+ 1 (* 2 3))))))
```

## Project layout

```
minic/              the compiler (written by hand)
  lexer.py          stage 1: characters → tokens
  parser.py         stage 1: tokens → abstract syntax tree
tests/
  cases/            sample tests from the course
  mine/             my own tests, written before the code
  run_tests.py      test harness
ai/                 AI-written version, kept only for comparison
BRIEF.md, SPEC.md   course brief and language specification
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

On Windows, where Python is usually called `python`, tell the test harness which command to use:

```bash
python tests/run_tests.py --cmd "python -m minic" tests/cases tests/mine
```

## How it is built

- **Tests first.** Each test is an input program (`.mc`) and its expected output (`.tokens` or `.ast`), worked out by hand from the language specification before any code was written.
- **Lexer.** A single loop over the source text. Follows two rules: maximal munch (take the longest match), then keyword priority. Accepts only the ASCII characters the specification allows, and tracks line numbers for error messages, including inside block comments.
- **Parser.** Recursive descent: one method per grammar rule. Operator precedence and associativity come from the shape of the grammar, not from a precedence table. The tree is built from nested tuples and printed as an S-expression.
- **Comparison with an AI.** A second lexer and parser, written by an AI from the specification alone, lives in `ai/`. Running the same tests on both versions, and comparing them on unusual inputs, found differences that my own tests had missed.

## Progress log

- **Stage 1 (complete):** lexer and recursive-descent parser written by hand. 31 tests of my own (16 lexer, 15 parser) plus the 9 course samples: all 40 pass. The AI-written version also passes all 40; comparing the two found that my lexer accepted non-ASCII letters and extra whitespace characters, which I then fixed.