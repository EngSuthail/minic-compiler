"""TH1, part 1: the lexer (SPEC.md, section 1).

Write this by hand. You may ask the Stage 1 tutor to explain ideas,
but not to write the code. The AI-written version goes in a separate folder.
"""
from dataclasses import dataclass

from .errors import MiniCError

KEYWORDS = {
    "int": "INT", "bool": "BOOL", "void": "VOID",
    "if": "IF", "else": "ELSE", "while": "WHILE",
    "return": "RETURN", "print": "PRINT",
    "true": "TRUE", "false": "FALSE",
}

OPERATORS = {
    "+": "PLUS", "-":"MINUS", "*": "STAR", "/": "SLASH",
    "%": "PERCENT", "<": "LT", "<=": "LE", ">":"GT", ">=":"GE",
    "==": "EQ", "!=":"NE", "&&": "AND", "||": "OR", "!":"NOT",
    "=":"ASSIGN", "(":"LPAREN", ")":"RPAREN", "{":"LBRACE", "}":"RBRACE",
    ";":"SEMI", "," :"COMMA"
}


@dataclass
class Token:
    kind: str      # e.g. "ID", "LE", "EOF"
    text: str      # the lexeme, e.g. "count", "<=", "" for EOF
    line: int      # line on which the token starts (from 1)


def tokenize(src: str) -> list[Token]:
    """Return the tokens of src, ending with an EOF token.

    Raise MiniCError(line, message) on the first lexical error.
    Remember the two rules: maximal munch, then keyword priority.
    """
    tokens = []
    i, line = 0, 1
    while i < len(src):
        c = src[i]
        if c.isspace():
            if c == "\n":
                line += 1
            i += 1

        elif c.isalpha() or c == "_":                          # start of a word: letter OR underscore
            start = i
            while i < len(src) and (src[i].isalnum() or src[i] == "_"):  # continue until letter/digit OR underscore
                i += 1
            text = src[start:i]                            # slice the word
            if text in KEYWORDS:
                kind = KEYWORDS[text]                      # look up the keyword's kind in the dictionary
            else:
                kind = "ID"                             
            tokens.append(Token(kind, text, line))

        elif c.isdigit():                                # start of a number
            start = i
            while i < len(src) and (src[i].isdigit()):
                i += 1
            num = src[start:i]
            kind = "NUM"
            tokens.append(Token(kind, num, line))

        elif src[i:i+2] == "//":                         # Handling the comment
            result = src.find("\n", i)
            if(result == -1):
                i = len(src)
            else:
                i = result

        elif src[i:i+2] == "/*":
            result = src.find("*/", i + 2)
            if(result == -1):
                raise MiniCError(line, f"unterminated comment")
            else:
                newline_count = src[i:result].count("\n")  # slice the comment text, count its newlines
                line += newline_count                      
                i = result + 2 
        
        elif src[i:i+2] in OPERATORS:                   # start of an Operator with the length 2
            kind = OPERATORS[src[i:i+2]]
            tokens.append(Token(kind, src[i:i+2], line ))
            i+=2

        elif c in OPERATORS:                            # start of an Operator with the length 1
            kind = OPERATORS[c]
            tokens.append(Token(kind, c, line))
            i+=1

        else:
            raise MiniCError(line, f"unexpected character {c!r}")
    tokens.append(Token("EOF", "", line))                  
    return tokens


