"""Recursive-descent parser: tokens -> AST (Phase 3). Implements the EBNF in docs/."""
from typing import List, Tuple

from . import ast_nodes as A
from .errors import Diagnostic, error
from .tokens import ASSIGN_OPS, Token, TokenType as T

_STMT_START = {T.LET, T.CONST, T.FN, T.RETURN, T.IF, T.WHILE, T.FOR, T.BREAK, T.CONTINUE, T.TRY, T.THROW}
MAX_ERRORS = 20


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[Token]):
        self.toks = tokens
        self.p = 0
        self.diags: List[Diagnostic] = []

    # -- token helpers -------------------------------------------------------
    def peek(self) -> Token: return self.toks[self.p]
    def prev(self) -> Token: return self.toks[self.p - 1]
    def at_end(self) -> bool: return self.peek().type == T.EOF
    def check(self, *types) -> bool: return self.peek().type in types

    def advance(self) -> Token:
        if not self.at_end():
            self.p += 1
        return self.toks[self.p - 1]

    def match(self, *types) -> bool:
        if self.check(*types):
            self.advance()
            return True
        return False

    @staticmethod
    def _show(tok: Token) -> str:
        return "end of file" if tok.type == T.EOF else f"'{tok.lexeme}'"

    def _report(self, code, msg, tok=None, at_prev_end=False):
        if len(self.diags) >= MAX_ERRORS:
            raise ParseError()
        if at_prev_end and self.p > 0:
            pt = self.prev()
            line, col = pt.line, pt.col + len(pt.lexeme)
        else:
            tok = tok or self.peek()
            line, col = tok.line, tok.col
        self.diags.append(error(code, msg, line, col, "parser"))

    def fail(self, code, msg, at_prev_end=False):
        self._report(code, msg, at_prev_end=at_prev_end)
        return ParseError()

    def consume(self, ttype, msg, code="E201", at_prev_end=False) -> Token:
        if self.check(ttype):
            return self.advance()
        raise self.fail(code, f"{msg}, found {self._show(self.peek())}", at_prev_end=at_prev_end)

    def ident(self, msg) -> Token:
        return self.consume(T.IDENT, msg)

    def synchronize(self):
        while not self.at_end():
            if self.p > 0 and self.prev().type == T.SEMICOLON:
                return
            if self.peek().type in _STMT_START or self.peek().type == T.RBRACE:
                return
            self.advance()

    # -- program / declarations -----------------------------------------------
    def parse(self) -> Tuple[A.Program, List[Diagnostic]]:
        body = []
        try:
            while not self.at_end():
                start = self.p
                try:
                    body.append(self.fn_decl() if self.check(T.FN) else self.declaration())
                except ParseError:
                    if len(self.diags) >= MAX_ERRORS:
                        break
                    self.synchronize()
                    if self.p == start:
                        self.advance()
        except ParseError:
            pass
        return A.Program(body=body, line=1, col=1), self.diags

    def fn_decl(self) -> A.FnDecl:
        kw = self.advance()
        name = self.ident("Expected function name after 'fn'")
        self.consume(T.LPAREN, "Expected '(' after function name")
        params: List[str] = []
        if not self.check(T.RPAREN):
            while True:
                params.append(self.ident("Expected parameter name").lexeme)
                if not self.match(T.COMMA):
                    break
        self.consume(T.RPAREN, "Expected ')' after parameters")
        body = self.block("function body")
        return A.FnDecl(name=name.lexeme, params=params, body=body, line=kw.line, col=kw.col)

    def declaration(self):
        if self.check(T.LET, T.CONST):
            return self.var_decl()
        if self.check(T.FN):
            self._report("E203", "Functions can only be declared at the top level of a program")
            return self.fn_decl()
        return self.statement()

    def var_decl(self) -> A.VarDecl:
        kw = self.advance()
        is_const = kw.type == T.CONST
        name = self.ident(f"Expected variable name after '{kw.lexeme}'")
        init = None
        if self.match(T.ASSIGN):
            init = self.expression()
        elif is_const:
            raise self.fail("E201", f"Constant '{name.lexeme}' must be initialized with '='")
        self.consume(T.SEMICOLON, "Expected ';' after variable declaration", at_prev_end=True)
        return A.VarDecl(name=name.lexeme, init=init, is_const=is_const, line=kw.line, col=kw.col)

    # -- statements -----------------------------------------------------------
    def block(self, what="block") -> A.Block:
        lb = self.consume(T.LBRACE, f"Expected '{{' before {what} (braces are required in MiniLang)")
        body = []
        while not self.check(T.RBRACE) and not self.at_end():
            start = self.p
            try:
                body.append(self.declaration())
            except ParseError:
                if len(self.diags) >= MAX_ERRORS:
                    raise
                self.synchronize()
                if self.p == start:
                    self.advance()
        self.consume(T.RBRACE, f"Expected '}}' to close {what}")
        return A.Block(body=body, line=lb.line, col=lb.col)

    def statement(self):
        t = self.peek()
        ty = t.type
        if ty == T.LBRACE: return self.block()
        if ty == T.IF: return self.if_stmt()
        if ty == T.WHILE: return self.while_stmt()
        if ty == T.FOR: return self.for_stmt()
        if ty == T.RETURN:
            self.advance()
            val = None if self.check(T.SEMICOLON) else self.expression()
            self.consume(T.SEMICOLON, "Expected ';' after return", at_prev_end=True)
            return A.Return(value=val, line=t.line, col=t.col)
        if ty in (T.BREAK, T.CONTINUE):
            self.advance()
            self.consume(T.SEMICOLON, f"Expected ';' after '{t.lexeme}'", at_prev_end=True)
            return (A.Break if ty == T.BREAK else A.Continue)(line=t.line, col=t.col)
        if ty == T.TRY: return self.try_stmt()
        if ty == T.THROW:
            self.advance()
            val = self.expression()
            self.consume(T.SEMICOLON, "Expected ';' after throw", at_prev_end=True)
            return A.Throw(value=val, line=t.line, col=t.col)
        return self.expr_stmt()

    def expr_stmt(self) -> A.ExprStmt:
        t = self.peek()
        e = self.expression()
        self.consume(T.SEMICOLON, "Expected ';' after expression", at_prev_end=True)
        return A.ExprStmt(expr=e, line=t.line, col=t.col)

    def if_stmt(self) -> A.If:
        kw = self.advance()
        self.consume(T.LPAREN, "Expected '(' after 'if'")
        cond = self.expression()
        self.consume(T.RPAREN, "Expected ')' after condition")
        then = self.block("if body")
        other = None
        if self.match(T.ELSE):
            other = self.if_stmt() if self.check(T.IF) else self.block("else body")
        return A.If(cond=cond, then=then, otherwise=other, line=kw.line, col=kw.col)

    def while_stmt(self) -> A.While:
        kw = self.advance()
        self.consume(T.LPAREN, "Expected '(' after 'while'")
        cond = self.expression()
        self.consume(T.RPAREN, "Expected ')' after condition")
        return A.While(cond=cond, body=self.block("loop body"), line=kw.line, col=kw.col)

    def for_stmt(self) -> A.For:
        kw = self.advance()
        self.consume(T.LPAREN, "Expected '(' after 'for'")
        if self.check(T.LET, T.CONST):
            init = self.var_decl()
        elif self.match(T.SEMICOLON):
            init = None
        else:
            init = self.expr_stmt()
        cond = None if self.check(T.SEMICOLON) else self.expression()
        self.consume(T.SEMICOLON, "Expected ';' after loop condition", at_prev_end=True)
        step = None if self.check(T.RPAREN) else self.expression()
        self.consume(T.RPAREN, "Expected ')' after for clauses")
        return A.For(init=init, cond=cond, step=step, body=self.block("loop body"), line=kw.line, col=kw.col)

    def try_stmt(self) -> A.Try:
        kw = self.advance()
        body = self.block("try body")
        self.consume(T.CATCH, "Expected 'catch' after try block")
        self.consume(T.LPAREN, "Expected '(' after 'catch'")
        name = self.ident("Expected a name for the caught value")
        self.consume(T.RPAREN, "Expected ')' after catch variable")
        cbody = self.block("catch body")
        return A.Try(body=body, catch_name=name.lexeme, catch_body=cbody, line=kw.line, col=kw.col)

    # -- expressions ------------------------------------------------------------
    def expression(self): return self.assignment()

    def assignment(self):
        left = self.logic_or()
        if self.peek().type in ASSIGN_OPS:
            op = self.advance()
            value = self.assignment()
            if not isinstance(left, (A.Identifier, A.Index)):
                self._report("E202", "Invalid assignment target: expected a variable or array element", tok=op)
            return A.Assign(target=left, op=op.lexeme, value=value, line=left.line, col=left.col)
        return left

    def _binary(self, sub, ops, cls=A.Binary):
        left = sub()
        while self.peek().type in ops:
            op = self.advance()
            left = cls(op=op.lexeme, left=left, right=sub(), line=left.line, col=left.col)
        return left

    def logic_or(self): return self._binary(self.logic_and, {T.OR}, A.Logical)
    def logic_and(self): return self._binary(self.equality, {T.AND}, A.Logical)
    def equality(self): return self._binary(self.comparison, {T.EQ, T.NEQ})
    def comparison(self): return self._binary(self.term, {T.LT, T.LTE, T.GT, T.GTE})
    def term(self): return self._binary(self.factor, {T.PLUS, T.MINUS})
    def factor(self): return self._binary(self.unary, {T.STAR, T.SLASH, T.PERCENT})

    def unary(self):
        if self.check(T.NOT, T.MINUS):
            op = self.advance()
            return A.Unary(op=op.lexeme, operand=self.unary(), line=op.line, col=op.col)
        return self.postfix()

    def postfix(self):
        e = self.primary()
        while True:
            if self.check(T.LPAREN):
                lp = self.advance()
                args = [] if self.check(T.RPAREN) else self.arguments()
                self.consume(T.RPAREN, "Expected ')' after arguments")
                if not isinstance(e, A.Identifier):
                    self._report("E206", "Only named functions can be called", tok=lp)
                e = A.Call(callee=e, args=args, line=e.line, col=e.col)
            elif self.check(T.LBRACKET):
                self.advance()
                idx = self.expression()
                self.consume(T.RBRACKET, "Expected ']' after index")
                e = A.Index(obj=e, index=idx, line=e.line, col=e.col)
            else:
                return e

    def arguments(self):
        args = [self.expression()]
        while self.match(T.COMMA):
            args.append(self.expression())
        return args

    def primary(self):
        t = self.peek()
        ty = t.type
        if ty == T.INT:
            self.advance(); return A.Literal(value=t.value, kind="int", line=t.line, col=t.col)
        if ty == T.FLOAT:
            self.advance(); return A.Literal(value=t.value, kind="float", line=t.line, col=t.col)
        if ty == T.STRING:
            self.advance(); return A.Literal(value=t.value, kind="string", line=t.line, col=t.col)
        if ty in (T.TRUE, T.FALSE):
            self.advance(); return A.Literal(value=ty == T.TRUE, kind="bool", line=t.line, col=t.col)
        if ty == T.NULL:
            self.advance(); return A.Literal(value=None, kind="null", line=t.line, col=t.col)
        if ty == T.IDENT:
            self.advance(); return A.Identifier(name=t.lexeme, line=t.line, col=t.col)
        if ty == T.LPAREN:
            self.advance()
            e = self.expression()
            self.consume(T.RPAREN, "Expected ')' after expression")
            return e
        if ty == T.LBRACKET:
            self.advance()
            elems = [] if self.check(T.RBRACKET) else self.arguments()
            self.consume(T.RBRACKET, "Expected ']' after array elements")
            return A.ArrayLit(elements=elems, line=t.line, col=t.col)
        raise self.fail("E204", f"Expected an expression, found {self._show(t)}")


def parse(tokens: List[Token]) -> Tuple[A.Program, List[Diagnostic]]:
    return Parser(tokens).parse()
