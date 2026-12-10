import unittest
from compiler.lexer import tokenize
from compiler.tokens import TokenType as T


def types(src):
    toks, d = tokenize(src)
    return [t.type for t in toks], d


class LexerTests(unittest.TestCase):
    def test_keywords_identifiers_numbers(self):
        ts, d = types("let x1 = 42; const pi = 3.14;")
        self.assertEqual(d, [])
        self.assertEqual(ts, [T.LET, T.IDENT, T.ASSIGN, T.INT, T.SEMICOLON, T.CONST, T.IDENT,
                              T.ASSIGN, T.FLOAT, T.SEMICOLON, T.EOF])

    def test_operators(self):
        ts, _ = types("== != <= >= && || += -= *= /= %= < > ! + - * / %")
        self.assertEqual(ts[:-1], [T.EQ, T.NEQ, T.LTE, T.GTE, T.AND, T.OR, T.PLUS_ASSIGN, T.MINUS_ASSIGN,
                                   T.STAR_ASSIGN, T.SLASH_ASSIGN, T.PERCENT_ASSIGN, T.LT, T.GT, T.NOT,
                                   T.PLUS, T.MINUS, T.STAR, T.SLASH, T.PERCENT])

    def test_positions(self):
        toks, _ = tokenize("let a\n  = 5;")
        self.assertEqual((toks[2].line, toks[2].col), (2, 3))

    def test_comments_skipped(self):
        ts, d = types("1 // hi\n/* multi\nline */ 2")
        self.assertEqual(ts, [T.INT, T.INT, T.EOF]); self.assertEqual(d, [])

    def test_string_escapes(self):
        toks, d = tokenize(r'"a\nb\"c\\"')
        self.assertEqual(d, []); self.assertEqual(toks[0].value, 'a\nb"c\\')

    def test_unterminated_string(self):
        _, d = tokenize('let s = "abc;')
        self.assertEqual(d[0].code, "E102"); self.assertEqual((d[0].line, d[0].col), (1, 9))

    def test_invalid_escape(self):
        _, d = tokenize(r'"a\qb"')
        self.assertEqual(d[0].code, "E103")

    def test_unexpected_char_and_hints(self):
        _, d = tokenize("let x = 5 & 3; @")
        self.assertEqual([x.code for x in d], ["E101", "E101"])
        self.assertIn("&&", d[0].message)

    def test_malformed_numbers(self):
        for src in ("5.", "12abc"):
            _, d = tokenize(src)
            self.assertEqual(d[0].code, "E105", src)

    def test_int_out_of_range(self):
        _, d = tokenize("9223372036854775808")
        self.assertEqual(d[0].code, "E106")
        _, d = tokenize("9223372036854775807")
        self.assertEqual(d, [])

    def test_unterminated_block_comment(self):
        _, d = tokenize("/* never closed")
        self.assertEqual(d[0].code, "E104")

    def test_multiple_errors_collected(self):
        _, d = tokenize("# $ \"x")
        self.assertEqual(len(d), 3)


if __name__ == "__main__":
    unittest.main()
