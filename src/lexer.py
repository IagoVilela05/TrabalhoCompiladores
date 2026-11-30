"""Analisador lexico PLY para a linguagem uC estendida (for, continue, +=/-=/*=/ /=)."""

import ply.lex as lex
from .types_sym import err

reserved = {
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "do": "DO",
    "for": "FOR",
    "break": "BREAK",
    "continue": "CONTINUE",
    "print": "PRINT",
    "read": "READ",
    "true": "TRUE",
    "false": "FALSE",
    "int": "INT",
    "float": "FLOAT",
    "char": "CHAR",
    "bool": "BOOL",
    "record": "RECORD",
}

tokens = [
    "ID",
    "NUM",
    "REAL",
    "CHARLIT",
    "PLUS",
    "MINUS",
    "TIMES",
    "DIVIDE",
    "PLUS_ASSIGN",
    "MINUS_ASSIGN",
    "TIMES_ASSIGN",
    "DIVIDE_ASSIGN",
    "EQ",
    "NE",
    "LE",
    "GE",
    "AND",
    "OR",
    "NOT",
    "LT",
    "GT",
    "ASSIGN",
] + list(reserved.values())

literals = "(){};,[]#&."
t_ignore = " \t\r"


def t_LINE_COMMENT(t):
    r"//[^\n]*"
    pass


def t_BLOCK_COMMENT(t):
    r"/\*(.|\n)*?\*/"
    t.lexer.lineno += t.value.count("\n")


def t_BLOCK_COMMENT_UNTERMINATED(t):
    r"/\*"
    err(f"linha {t.lexer.lineno}: erro léxico: comentário não fechado")


def t_BAD_EXPONENT(t):
    r"\d+(?:\.\d+)?[eE](?:[+-](?![0-9])|(?![0-9+-]))"
    err(f"linha {t.lexer.lineno}: erro léxico: expoente sem dígitos")


def t_REAL(t):
    r"\d+\.\d+([eE][+-]?\d+)?|\d+[eE][+-]?\d+"
    t.value = float(t.value)
    return t


def t_NUM(t):
    r"\d+"
    t.value = int(t.value)
    return t


def t_CHARLIT(t):
    r"'([^'\\\n]|\\[nt0\\'])'"
    corpo = t.value[1:-1]
    escapes = {r"\n": 10, r"\t": 9, r"\0": 0, r"\\": 92, r"\'": 39}
    t.value = escapes[corpo] if corpo in escapes else ord(corpo)
    return t


def t_ID(t):
    r"[a-zA-Z_][a-zA-Z0-9_]*"
    t.type = reserved.get(t.value, "ID")
    return t


t_PLUS_ASSIGN = r"\+="
t_MINUS_ASSIGN = r"-="
t_TIMES_ASSIGN = r"\*="
t_DIVIDE_ASSIGN = r"/="
t_EQ = r"=="
t_NE = r"!="
t_LE = r"<="
t_GE = r">="
t_AND = r"&&"
t_OR = r"\|\|"

t_NOT = r"!"
t_LT = r"<"
t_GT = r">"
t_ASSIGN = r"="
t_PLUS = r"\+"
t_MINUS = r"-"
t_TIMES = r"\*"
t_DIVIDE = r"/"


def t_newline(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


def t_error(t):
    err(f"linha {t.lexer.lineno}: erro léxico: caractere ilegal {t.value[0]!r}")


def build_lexer():
    lexer = lex.lex()
    lexer.lineno = 1
    return lexer


def tokenize(source):
    """Retorna lista de tokens (linha, tipo, valor) para inspecao de fases."""
    lexer = build_lexer()
    lexer.input(source)
    out = []
    while True:
        tok = lexer.token()
        if not tok:
            break
        out.append((tok.lineno, tok.type, tok.value))
    return out
