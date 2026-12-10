"""Lexer / tokenizer: source text -> tokens (Phase 2)."""
from typing import List, Tuple

from .errors import Diagnostic, error
from .tokens import KEYWORDS, Token, TokenType as T

INT_MAX = 2 ** 63 - 1
_TWO = {"==": T.EQ, "!=": T.NEQ, "<=": T.LTE, ">=": T.GTE, "&&": T.AND, "||": T.OR,
        "+=": T.PLUS_ASSIGN, "-=": T.MINUS_ASSIGN, "*=": T.STAR_ASSIGN,
        "/=": T.SLASH_ASSIGN, "%=": T.PERCENT_ASSIGN}
_ONE = {"+": T.PLUS, "-": T.MINUS, "*": T.STAR, "/": T.SLASH, "%": T.PERCENT, "<": T.LT,
        ">": T.GT, "!": T.NOT, "=": T.ASSIGN, "(": T.LPAREN, ")": T.RPAREN, "{": T.LBRACE,
        "}": T.RBRACE, "[": T.LBRACKET, "]": T.RBRACKET, ",": T.COMMA, ";": T.SEMICOLON}
_ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}


class Lexer:
    def __init__(self, source: str):
        self.src = source
        self.i = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []
        self.diags: List[Diagnostic] = []

    # -- helpers -----------------------------------------------------------
    def _peek(self, k: int = 0) -> str:
        j = self.i + k
        return self.src[j] if j < len(self.src) else ""

    def _adv(self) -> str:
        c = self.src[self.i]
        self.i += 1
        if c == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def _err(self, code, msg, line, col):
        self.diags.append(error(code, msg, line, col, "lexer"))

    def _add(self, ttype, lexeme, value, line, col):
        self.tokens.append(Token(ttype, lexeme, value, line, col))

    # -- main loop -----------------------------------------------------------
    def tokenize(self) -> Tuple[List[Token], List[Diagnostic]]:
        while self.i < len(self.src):
            c = self._peek()
            line, col = self.line, self.col
            if c in " \t\r\n":
                self._adv()
            elif c == "/" and self._peek(1) == "/":
                while self.i < len(self.src) and self._peek() != "\n":
                    self._adv()
            elif c == "/" and self._peek(1) == "*":
                self._block_comment(line, col)
            elif c.isascii() and c.isdigit():
                self._number(line, col)
            elif c == "_" or (c.isascii() and c.isalpha()):
                self._identifier(line, col)
            elif c == '"':
                self._string(line, col)
            else:
                self._operator(c, line, col)
        self._add(T.EOF, "", None, self.line, self.col)
        return self.tokens, self.diags

    def _block_comment(self, line, col):
        self._adv(); self._adv()
        while self.i < len(self.src):
            if self._peek() == "*" and self._peek(1) == "/":
                self._adv(); self._adv()
                return
            self._adv()
        self._err("E104", "Unterminated block comment", line, col)

    def _identifier(self, line, col):
        start = self.i
        while self._peek() == "_" or (self._peek().isascii() and self._peek().isalnum()):
            self._adv()
        text = self.src[start:self.i]
        self._add(KEYWORDS.get(text, T.IDENT), text, text if text not in KEYWORDS else None, line, col)

    def _number(self, line, col):
        start = self.i
        while self._peek().isascii() and self._peek().isdigit():
            self._adv()
        is_float = False
        if self._peek() == ".":
            if self._peek(1).isascii() and self._peek(1).isdigit():
                is_float = True
                self._adv()
                while self._peek().isascii() and self._peek().isdigit():
                    self._adv()
            else:
                self._adv()
                self._err("E105", f"Malformed number '{self.src[start:self.i]}': digits are required after '.'", line, col)
                return
        if self._peek() == "_" or (self._peek().isascii() and self._peek().isalpha()):
            while self._peek() == "_" or (self._peek().isascii() and self._peek().isalnum()):
                self._adv()
            self._err("E105", f"Malformed number '{self.src[start:self.i]}'", line, col)
            return
        text = self.src[start:self.i]
        if is_float:
            self._add(T.FLOAT, text, float(text), line, col)
        else:
            value = int(text)
            if value > INT_MAX:
                self._err("E106", f"Integer literal '{text}' is out of range (max {INT_MAX})", line, col)
                return
            self._add(T.INT, text, value, line, col)

    def _string(self, line, col):
        start = self.i
        self._adv()  # opening quote
        chars = []
        while True:
            if self.i >= len(self.src) or self._peek() == "\n":
                self._err("E102", "Unterminated string literal", line, col)
                return
            c = self._adv()
            if c == '"':
                break
            if c == "\\":
                if self.i >= len(self.src) or self._peek() == "\n":
                    continue
                ec_line, ec_col = self.line, self.col - 1
                e = self._adv()
                if e in _ESCAPES:
                    chars.append(_ESCAPES[e])
                else:
                    self._err("E103", f"Invalid escape sequence '\\{e}'", ec_line, ec_col)
                    chars.append(e)
            else:
                chars.append(c)
        self._add(T.STRING, self.src[start:self.i], "".join(chars), line, col)

    def _operator(self, c, line, col):
        two = c + self._peek(1)
        if two in _TWO:
            self._adv(); self._adv()
            self._add(_TWO[two], two, None, line, col)
        elif c in _ONE:
            self._adv()
            self._add(_ONE[c], c, None, line, col)
        else:
            self._adv()
            hint = {"&": " (did you mean '&&'?)", "|": " (did you mean '||'?)"}.get(c, "")
            self._err("E101", f"Unexpected character '{c}'{hint}", line, col)


def tokenize(source: str) -> Tuple[List[Token], List[Diagnostic]]:
    return Lexer(source).tokenize()
