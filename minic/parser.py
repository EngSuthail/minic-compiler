"""TH1, part 2: the parser (SPEC.md, section 2).

A recursive-descent parser: one method per grammar rule, choosing what to do
by looking at the next token (and, for assignment, the one after it).
Write this by hand; the AI-written version goes in a separate folder.

Build the tree from tuples (see sexp.py) or from your own classes.
"""
from .errors import MiniCError
from .lexer import Token


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, ahead: int = 0) -> Token:
        """The token `ahead` places after the current one (EOF at the end)."""
        return self.tokens[min(self.pos + ahead, len(self.tokens) - 1)]

    def expect(self, kind: str) -> Token:
        """Consume the next token if it is `kind`; otherwise raise an error."""
        tok = self.peek()
        if tok.kind != kind:
            found = "end of input" if tok.kind == "EOF" else repr(tok.text)
            raise MiniCError(tok.line, f"expected {kind}, found {found}")
        self.pos += 1
        return tok

    def program(self):
        """program = { function } EOF ;"""
        funcs = []
        while self.peek().kind != "EOF":              
            funcs.append(self.function())
        self.expect("EOF")
        return ("program", *funcs)

    def function(self):
        """function = type ID "(" [ params ] ")" block ;"""
        ftype = self.type_()
        name = self.expect("ID").text
        self.expect("LPAREN")
        params = []
        if self.peek().kind != "RPAREN":                 # at least one parameter?
            params.append(self.param())
            while self.match("COMMA"):                  # comma → another parameter
                params.append(self.param())
        self.expect("RPAREN")
        body = self.block()                           # the function's { ... }
        return ("func", ftype, name, ("params", *params), body)

    def param(self):
        """param = type ID ;"""
        ptype = self.type_()
        name = self.expect("ID").text
        return ("param", ptype, name)

    def type_(self):
        """type = "int" | "bool" | "void" ;"""
        if self.match("INT", "BOOL", "VOID"):
            return self.previous().text
        tok = self.peek()
        raise MiniCError(tok.line, f"expected a type, found {tok.text!r}")

    def match(self, *kinds):
        """If the current token is one of `kinds`, consume it and return True."""
        if self.peek().kind in kinds:          
            self.pos += 1                       
            return True
        return False

    def previous(self):
        """The token just consumed."""
        return self.tokens[self.pos - 1]

    def primary(self):
        """primary = NUM | "true" | "false" | ID | "(" expr ")" ;   (calls come later)"""
        if self.match("ID"):
            name = self.previous().text              
            if self.match("LPAREN"):                 
                args = []
                if self.peek().kind != "RPAREN":     
                    args.append(self.expr())         
                    while self.match("COMMA"):           
                        args.append(self.expr())
                self.expect("RPAREN")                     
                return ("call", name, *args)         
            return name                              
        if self.match("NUM", "TRUE", "FALSE"):
            return self.previous().text         
        if self.match("LPAREN"):
            inner = self.expr()                
            self.expect("RPAREN")                   
            return inner                      
        tok = self.peek()
        raise MiniCError(tok.line, f"expected an expression, found {tok.text!r}")

    def unary(self):
        """unary = ( "-" | "!" ) unary | primary ;"""
        if self.match("MINUS"):
            return ("neg", self.unary())         
        if self.match("NOT"):
            return ("!", self.unary())        
        return self.primary()                   

    def term(self):
        """term = unary { ( "*" | "/" | "%" ) unary } ;"""
        left = self.unary()                     
        while self.match("STAR", "SLASH", "PERCENT"):       
            op = self.previous().text
            right = self.unary()                 
            left = (op, left, right)             
        return left

    def additive(self):
        """additive = term { ( "+" | "-" ) term } ;"""
        left = self.term()                      
        while self.match("PLUS", "MINUS"):      
            op = self.previous().text
            right = self.term()                 
            left = (op, left, right)             
        return left

    def relational(self):
        """relational = additive { ( "<" | "<=" | ">" | ">=" ) additive } ;"""
        left = self.additive()                      
        while self.match("LT", "LE", "GT", "GE"):       
            op = self.previous().text
            right = self.additive()                 
            left = (op, left, right)              
        return left

    def equality(self):
        """equality = relational { ( "==" | "!=" ) relational } ;"""
        left = self.relational()                      
        while self.match("EQ", "NE"):       
            op = self.previous().text
            right = self.relational()                 
            left = (op, left, right)              
        return left

    def and_expr(self):
        """and_expr = equality { ( "&&" ) equality } ;"""
        left = self.equality()                      
        while self.match("AND"):       
            op = self.previous().text
            right = self.equality()                 
            left = (op, left, right)              
        return left

    def expr(self):
        """expr = ID "=" expr | or ;"""
        if self.peek().kind == "ID" and self.peek(1).kind == "ASSIGN":   
            name = self.expect("ID").text          
            self.expect("ASSIGN")                       
            value = self.expr()                        
            return ("=", name, value)             
        return self.or_expr()                          

    def or_expr(self):
        """or_expr = and_expr { ( "||" ) and_expr } ;"""
        left = self.and_expr()                      
        while self.match("OR"):       
            op = self.previous().text
            right = self.and_expr()                 
            left = (op, left, right)              
        return left

    def block(self):
        """block = "{" { statement } "}" ;"""
        self.expect("LBRACE")
        stmts = []
        while self.peek().kind != "RBRACE" and self.peek().kind != "EOF":   # until the closing brace
            stmts.append(self.statement())
        self.expect("RBRACE")
        return ("block", *stmts)

    def vardecl(self):
        """vardecl = type ID [ "=" expr ] ";" ;"""
        vtype = self.previous().text                 # the type word was just matched by statement()
        name = self.expect("ID").text
        if self.match("ASSIGN"):                          
            value = self.expr()
            self.expect("SEMI")
            return ("var", vtype, name, value)
        self.expect("SEMI")
        return ("var", vtype, name)

    def statement(self):
        """statement = vardecl | if | while | return | print | block | expr ";" ;"""
        if self.match("INT", "BOOL", "VOID"):
            return self.vardecl()
        if self.match("IF"):
            self.expect("LPAREN")
            cond = self.expr()
            self.expect("RPAREN")
            then = self.statement()
            if self.match("ELSE"):                      
                return ("if", cond, then, self.statement())
            return ("if", cond, then)
        if self.match("WHILE"):
            self.expect("LPAREN")                                     
            cond = self.expr()
            self.expect("RPAREN")
            body = self.statement()
            return ("while", cond, body)
        if self.match("RETURN"):
            if self.match("SEMI"):                   
                return ("return",)                            
            value = self.expr()
            self.expect("SEMI")
            return ("return", value)
        if self.match("PRINT"):
            self.expect("LPAREN")                                      
            value = self.expr()
            self.expect("RPAREN")
            self.expect("SEMI")
            return ("print", value)
        if self.peek().kind == "LBRACE":             # peek, don't match: block() expects the "{" itself
            return self.block()
        value = self.expr()                          
        self.expect("SEMI")
        return ("expr", value)


def parse(tokens: list[Token]):
    return Parser(tokens).program()
