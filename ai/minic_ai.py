#!/usr/bin/env python3
"""Lexer and recursive-descent parser for MiniC (CO5040 / CO521, v1.0).

Usage:
    python minic_ai.py tokens FILE.mc
    python minic_ai.py parse FILE.mc
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple


class MiniCError(Exception):
    """Raised on the first lexical or syntax error."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(message)
        self.line = line
        self.message = message

    def __str__(self) -> str:
        return f"error: line {self.line}: {self.message}"


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

KEYWORDS = {
    "int": "INT",
    "bool": "BOOL",
    "void": "VOID",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "return": "RETURN",
    "print": "PRINT",
    "true": "TRUE",
    "false": "FALSE",
}

TWO_CHAR_TOKENS = {
    "<=": "LE",
    ">=": "GE",
    "==": "EQ",
    "!=": "NE",
    "&&": "AND",
    "||": "OR",
}

ONE_CHAR_TOKENS = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "%": "PERCENT",
    "<": "LT",
    ">": "GT",
    "!": "NOT",
    "=": "ASSIGN",
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    ";": "SEMI",
    ",": "COMMA",
}


@dataclass(frozen=True)
class Token:
    kind: str
    lexeme: str
    line: int


def _is_ident_start(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_"


def _is_ident_part(ch: str) -> bool:
    return _is_ident_start(ch) or ("0" <= ch <= "9")


def _is_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def tokenize(source: str) -> List[Token]:
    """Convert MiniC ASCII source text into a list of tokens ending with EOF."""
    tokens: List[Token] = []
    n = len(source)
    i = 0
    line = 1

    while i < n:
        ch = source[i]

        # Whitespace
        if ch in (" ", "\t", "\r"):
            i += 1
            continue
        if ch == "\n":
            line += 1
            i += 1
            continue

        # Comments
        if ch == "/" and i + 1 < n:
            nxt = source[i + 1]
            if nxt == "/":
                i += 2
                while i < n and source[i] != "\n":
                    i += 1
                continue
            if nxt == "*":
                start_line = line
                i += 2
                closed = False
                while i + 1 < n:
                    if source[i] == "*" and source[i + 1] == "/":
                        i += 2
                        closed = True
                        break
                    if source[i] == "\n":
                        line += 1
                    i += 1
                if not closed:
                    raise MiniCError(start_line, "unterminated block comment")
                continue

        # Identifiers and keywords (maximal munch + keyword priority)
        if _is_ident_start(ch):
            start = i
            i += 1
            while i < n and _is_ident_part(source[i]):
                i += 1
            lexeme = source[start:i]
            kind = KEYWORDS.get(lexeme, "ID")
            tokens.append(Token(kind, lexeme, line))
            continue

        # Integer literals
        if _is_digit(ch):
            start = i
            i += 1
            while i < n and _is_digit(source[i]):
                i += 1
            tokens.append(Token("NUM", source[start:i], line))
            continue

        # Two-character operators (maximal munch)
        if i + 1 < n:
            two = source[i : i + 2]
            kind = TWO_CHAR_TOKENS.get(two)
            if kind is not None:
                tokens.append(Token(kind, two, line))
                i += 2
                continue

        # Single-character operators and punctuation
        kind = ONE_CHAR_TOKENS.get(ch)
        if kind is not None:
            tokens.append(Token(kind, ch, line))
            i += 1
            continue

        # Anything else is a lexical error
        raise MiniCError(line, f"unexpected character {ch!r}")

    tokens.append(Token("EOF", "", line))
    return tokens


# ---------------------------------------------------------------------------
# AST nodes (lightweight dataclasses with S-expression rendering)
# ---------------------------------------------------------------------------

class Node:
    def to_sexp(self, indent: int = 0) -> str:
        raise NotImplementedError


def _pad(indent: int) -> str:
    return "  " * indent


@dataclass
class Program(Node):
    functions: List[FuncDef]

    def to_sexp(self, indent: int = 0) -> str:
        if not self.functions:
            return "(program)"
        parts = "\n".join(fn.to_sexp(indent + 1) for fn in self.functions)
        return f"(program\n{parts})"


@dataclass
class FuncDef(Node):
    ret_type: str
    name: str
    params: List[Tuple[str, str]]
    body: Block

    def to_sexp(self, indent: int = 0) -> str:
        if self.params:
            p_str = " ".join(f"(param {t} {name})" for t, name in self.params)
            params_sexp = f"(params {p_str})"
        else:
            params_sexp = "(params)"
        return (
            f"{_pad(indent)}(func {self.ret_type} {self.name} {params_sexp}\n"
            f"{self.body.to_sexp(indent + 1)})"
        )


@dataclass
class Block(Node):
    statements: List[Node]

    def to_sexp(self, indent: int = 0) -> str:
        if not self.statements:
            return f"{_pad(indent)}(block)"
        parts = "\n".join(stmt.to_sexp(indent + 1) for stmt in self.statements)
        return f"{_pad(indent)}(block\n{parts})"


@dataclass
class VarDecl(Node):
    var_type: str
    name: str
    init: Optional[Node]

    def to_sexp(self, indent: int = 0) -> str:
        if self.init is None:
            return f"{_pad(indent)}(var {self.var_type} {self.name})"
        return f"{_pad(indent)}(var {self.var_type} {self.name} {self.init.to_sexp()})"


@dataclass
class IfStmt(Node):
    cond: Node
    then_branch: Node
    else_branch: Optional[Node]

    def to_sexp(self, indent: int = 0) -> str:
        then_s = self.then_branch.to_sexp(indent + 1)
        if self.else_branch is None:
            return f"{_pad(indent)}(if {self.cond.to_sexp()}\n{then_s})"
        else_s = self.else_branch.to_sexp(indent + 1)
        return f"{_pad(indent)}(if {self.cond.to_sexp()}\n{then_s}\n{else_s})"


@dataclass
class WhileStmt(Node):
    cond: Node
    body: Node

    def to_sexp(self, indent: int = 0) -> str:
        return (
            f"{_pad(indent)}(while {self.cond.to_sexp()}\n"
            f"{self.body.to_sexp(indent + 1)})"
        )


@dataclass
class ReturnStmt(Node):
    value: Optional[Node]

    def to_sexp(self, indent: int = 0) -> str:
        if self.value is None:
            return f"{_pad(indent)}(return)"
        return f"{_pad(indent)}(return {self.value.to_sexp()})"


@dataclass
class PrintStmt(Node):
    value: Node

    def to_sexp(self, indent: int = 0) -> str:
        return f"{_pad(indent)}(print {self.value.to_sexp()})"


@dataclass
class ExprStmt(Node):
    expr: Node

    def to_sexp(self, indent: int = 0) -> str:
        return f"{_pad(indent)}(expr {self.expr.to_sexp()})"


@dataclass
class Assign(Node):
    name: str
    value: Node

    def to_sexp(self, indent: int = 0) -> str:
        return f"(= {self.name} {self.value.to_sexp()})"


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node

    def to_sexp(self, indent: int = 0) -> str:
        return f"({self.op} {self.left.to_sexp()} {self.right.to_sexp()})"


@dataclass
class Unary(Node):
    op: str
    operand: Node

    def to_sexp(self, indent: int = 0) -> str:
        tag = "neg" if self.op == "-" else "!"
        return f"({tag} {self.operand.to_sexp()})"


@dataclass
class Call(Node):
    name: str
    args: List[Node]

    def to_sexp(self, indent: int = 0) -> str:
        if not self.args:
            return f"(call {self.name})"
        args_s = " ".join(arg.to_sexp() for arg in self.args)
        return f"(call {self.name} {args_s})"


@dataclass
class Atom(Node):
    lexeme: str

    def to_sexp(self, indent: int = 0) -> str:
        return self.lexeme


# ---------------------------------------------------------------------------
# Recursive-descent parser
# ---------------------------------------------------------------------------

TYPE_TOKENS = ("INT", "BOOL", "VOID")


class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def current(self) -> Token:
        return self.peek(0)

    def advance(self) -> Token:
        tok = self.current()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def match(self, *kinds: str) -> Optional[Token]:
        if self.current().kind in kinds:
            return self.advance()
        return None

    def expect(self, kind: str, description: str) -> Token:
        tok = self.current()
        if tok.kind == kind:
            return self.advance()
        found = "end of input" if tok.kind == "EOF" else f"{tok.lexeme!r}"
        raise MiniCError(tok.line, f"expected {description}, got {found}")

    # program = { function } EOF ;
    def parse_program(self) -> Program:
        functions: List[FuncDef] = []
        while self.current().kind != "EOF":
            functions.append(self.parse_function())
        return Program(functions)

    # type = "int" | "bool" | "void" ;
    def parse_type(self) -> str:
        tok = self.current()
        if tok.kind in TYPE_TOKENS:
            self.advance()
            return tok.lexeme
        found = "end of input" if tok.kind == "EOF" else f"{tok.lexeme!r}"
        raise MiniCError(tok.line, f"expected type, got {found}")

    # function = type ID "(" [ params ] ")" block ;
    def parse_function(self) -> FuncDef:
        ret_type = self.parse_type()
        name = self.expect("ID", "function name").lexeme
        self.expect("LPAREN", "'('")
        params: List[Tuple[str, str]] = []
        if self.current().kind != "RPAREN":
            params = self.parse_params()
        self.expect("RPAREN", "')'")
        body = self.parse_block()
        return FuncDef(ret_type, name, params, body)

    # params = param { "," param } ;
    # param  = type ID ;
    def parse_params(self) -> List[Tuple[str, str]]:
        params: List[Tuple[str, str]] = []
        while True:
            p_type = self.parse_type()
            p_name = self.expect("ID", "parameter name").lexeme
            params.append((p_type, p_name))
            if self.match("COMMA") is None:
                break
        return params

    # block = "{" { statement } "}" ;
    def parse_block(self) -> Block:
        self.expect("LBRACE", "'{'")
        stmts: List[Node] = []
        while self.current().kind not in ("RBRACE", "EOF"):
            stmts.append(self.parse_statement())
        self.expect("RBRACE", "'}'")
        return Block(stmts)

    # statement = vardecl
    #           | "if" "(" expr ")" statement [ "else" statement ]
    #           | "while" "(" expr ")" statement
    #           | "return" [ expr ] ";"
    #           | "print" "(" expr ")" ";"
    #           | block
    #           | expr ";" ;
    def parse_statement(self) -> Node:
        tok = self.current()

        if tok.kind in TYPE_TOKENS:
            return self.parse_vardecl()

        if tok.kind == "IF":
            self.advance()
            self.expect("LPAREN", "'('")
            cond = self.parse_expr()
            self.expect("RPAREN", "')'")
            then_branch = self.parse_statement()
            else_branch: Optional[Node] = None
            if self.match("ELSE") is not None:
                else_branch = self.parse_statement()
            return IfStmt(cond, then_branch, else_branch)

        if tok.kind == "WHILE":
            self.advance()
            self.expect("LPAREN", "'('")
            cond = self.parse_expr()
            self.expect("RPAREN", "')'")
            body = self.parse_statement()
            return WhileStmt(cond, body)

        if tok.kind == "RETURN":
            self.advance()
            value: Optional[Node] = None
            if self.current().kind != "SEMI":
                value = self.parse_expr()
            self.expect("SEMI", "';'")
            return ReturnStmt(value)

        if tok.kind == "PRINT":
            self.advance()
            self.expect("LPAREN", "'('")
            value = self.parse_expr()
            self.expect("RPAREN", "')'")
            self.expect("SEMI", "';'")
            return PrintStmt(value)

        if tok.kind == "LBRACE":
            return self.parse_block()

        expr = self.parse_expr()
        self.expect("SEMI", "';'")
        return ExprStmt(expr)

    # vardecl = type ID [ "=" expr ] ";" ;
    def parse_vardecl(self) -> VarDecl:
        var_type = self.parse_type()
        name = self.expect("ID", "variable name").lexeme
        init: Optional[Node] = None
        if self.match("ASSIGN") is not None:
            init = self.parse_expr()
        self.expect("SEMI", "';'")
        return VarDecl(var_type, name, init)

    # expr = ID "=" expr | or ;
    def parse_expr(self) -> Node:
        if self.current().kind == "ID" and self.peek(1).kind == "ASSIGN":
            name = self.advance().lexeme
            self.advance()  # consume '='
            value = self.parse_expr()
            return Assign(name, value)
        return self.parse_or()

    # or = and { "||" and } ;
    def parse_or(self) -> Node:
        node = self.parse_and()
        while self.current().kind == "OR":
            op = self.advance().lexeme
            right = self.parse_and()
            node = Binary(op, node, right)
        return node

    # and = equality { "&&" equality } ;
    def parse_and(self) -> Node:
        node = self.parse_equality()
        while self.current().kind == "AND":
            op = self.advance().lexeme
            right = self.parse_equality()
            node = Binary(op, node, right)
        return node

    # equality = relational { ( "==" | "!=" ) relational } ;
    def parse_equality(self) -> Node:
        node = self.parse_relational()
        while self.current().kind in ("EQ", "NE"):
            op = self.advance().lexeme
            right = self.parse_relational()
            node = Binary(op, node, right)
        return node

    # relational = additive { ( "<" | "<=" | ">" | ">=" ) additive } ;
    def parse_relational(self) -> Node:
        node = self.parse_additive()
        while self.current().kind in ("LT", "LE", "GT", "GE"):
            op = self.advance().lexeme
            right = self.parse_additive()
            node = Binary(op, node, right)
        return node

    # additive = term { ( "+" | "-" ) term } ;
    def parse_additive(self) -> Node:
        node = self.parse_term()
        while self.current().kind in ("PLUS", "MINUS"):
            op = self.advance().lexeme
            right = self.parse_term()
            node = Binary(op, node, right)
        return node

    # term = unary { ( "*" | "/" | "%" ) unary } ;
    def parse_term(self) -> Node:
        node = self.parse_unary()
        while self.current().kind in ("STAR", "SLASH", "PERCENT"):
            op = self.advance().lexeme
            right = self.parse_unary()
            node = Binary(op, node, right)
        return node

    # unary = ( "-" | "!" ) unary | primary ;
    def parse_unary(self) -> Node:
        if self.current().kind in ("MINUS", "NOT"):
            op = self.advance().lexeme
            operand = self.parse_unary()
            return Unary(op, operand)
        return self.parse_primary()

    # primary = NUM | "true" | "false"
    #         | ID
    #         | ID "(" [ expr { "," expr } ] ")"
    #         | "(" expr ")" ;
    def parse_primary(self) -> Node:
        tok = self.current()

        if tok.kind in ("NUM", "TRUE", "FALSE"):
            self.advance()
            return Atom(tok.lexeme)

        if tok.kind == "ID":
            self.advance()
            if self.match("LPAREN") is not None:
                args: List[Node] = []
                if self.current().kind != "RPAREN":
                    args.append(self.parse_expr())
                    while self.match("COMMA") is not None:
                        args.append(self.parse_expr())
                self.expect("RPAREN", "')'")
                return Call(tok.lexeme, args)
            return Atom(tok.lexeme)

        if tok.kind == "LPAREN":
            self.advance()
            expr = self.parse_expr()
            self.expect("RPAREN", "')'")
            return expr

        found = "end of input" if tok.kind == "EOF" else f"{tok.lexeme!r}"
        raise MiniCError(tok.line, f"expected expression, got {found}")


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main(argv: List[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("tokens", "parse"):
        print(f"usage: {argv[0]} (tokens|parse) FILE.mc", file=sys.stderr)
        return 1

    cmd, path = argv[1], argv[2]
    try:
        with open(path, "r", encoding="latin-1", newline="") as f:
            source = f.read()
    except OSError as exc:
        print(f"error: line 1: could not read file: {exc.strerror}", file=sys.stderr)
        return 1

    try:
        tokens = tokenize(source)
        if cmd == "tokens":
            for tok in tokens:
                if tok.kind == "EOF":
                    print(f"{tok.line} EOF")
                else:
                    print(f"{tok.line} {tok.kind} {tok.lexeme}")
        else:
            ast = Parser(tokens).parse_program()
            print(ast.to_sexp())
    except MiniCError as err:
        print(str(err))
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))