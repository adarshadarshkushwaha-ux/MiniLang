"""Token definitions for MiniLang (Phase 2 - lexical analysis)."""
from dataclasses import dataclass
from enum import Enum
from typing import Any

_KEYWORDS = ["let", "const", "fn", "return", "if", "else", "while", "for", "break",
             "continue", "true", "false", "null", "try", "catch", "throw"]


class TokenType(Enum):
    # literals / names
    INT = "INT"
    FLOAT = "FLOAT"
    STRING = "STRING"
    IDENT = "IDENT"
    # keywords
    LET = "let"
    CONST = "const"
    FN = "fn"
    RETURN = "return"
    IF = "if"
    ELSE = "else"
    WHILE = "while"
    FOR = "for"
    BREAK = "break"
    CONTINUE = "continue"
    TRUE = "true"
    FALSE = "false"
    NULL = "null"
    TRY = "try"
    CATCH = "catch"
    THROW = "throw"
    # arithmetic
    PLUS = "+"
    MINUS = "-"
    STAR = "*"
    SLASH = "/"
    PERCENT = "%"
    # comparison
    EQ = "=="
    NEQ = "!="
    LT = "<"
    LTE = "<="
    GT = ">"
    GTE = ">="
    # logical
    AND = "&&"
    OR = "||"
    NOT = "!"
    # assignment
    ASSIGN = "="
    PLUS_ASSIGN = "+="
    MINUS_ASSIGN = "-="
    STAR_ASSIGN = "*="
    SLASH_ASSIGN = "/="
    PERCENT_ASSIGN = "%="
    # punctuation
    LPAREN = "("
    RPAREN = ")"
    LBRACE = "{"
    RBRACE = "}"
    LBRACKET = "["
    RBRACKET = "]"
    COMMA = ","
    SEMICOLON = ";"
    EOF = "EOF"


KEYWORDS = {t.value: t for t in TokenType if t.value in _KEYWORDS}
ASSIGN_OPS = {TokenType.ASSIGN, TokenType.PLUS_ASSIGN, TokenType.MINUS_ASSIGN,
              TokenType.STAR_ASSIGN, TokenType.SLASH_ASSIGN, TokenType.PERCENT_ASSIGN}
_PUNCT = {TokenType.LPAREN, TokenType.RPAREN, TokenType.LBRACE, TokenType.RBRACE,
          TokenType.LBRACKET, TokenType.RBRACKET, TokenType.COMMA, TokenType.SEMICOLON}


@dataclass
class Token:
    type: TokenType
    lexeme: str
    value: Any
    line: int
    col: int

    @property
    def category(self) -> str:
        if self.type in (TokenType.INT, TokenType.FLOAT, TokenType.STRING):
            return "literal"
        if self.type == TokenType.IDENT:
            return "identifier"
        if self.type == TokenType.EOF:
            return "eof"
        if self.type.value in KEYWORDS:
            return "keyword"
        if self.type in _PUNCT:
            return "punctuation"
        return "operator"

    def to_dict(self) -> dict:
        return {"type": self.type.name, "lexeme": self.lexeme, "line": self.line,
                "col": self.col, "category": self.category}
