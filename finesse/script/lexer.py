# flake8: noqa

"""Finesse kat-script lexer."""

import logging
import re
from sly import Lexer

from finesse.script.spec import KatSpec

LOGGER = logging.getLogger(__name__)
KATSPEC = KatSpec()


class KatLEX(Lexer):
    """Kat lexer, default state."""

    tokens = {NAMESPACE, FIELD, NEWLINE}

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    def __init__(self):
        self.has_namespace = False
        self.nesting = []
        self.errors = []

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")

    @_(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b")
    def ID(self, t):
        """ID token.

        Once we see the first non-namespace ID, we enter the parameter lexing state. That means
        that "model myname" will trigger the new state, since "model" is a namespace, but
        alternatively "myname" on its own will trigger it since "myname" is not a namespace. In the
        latter case the "model" namespace is assumed.
        """

        is_namespace_token = KATSPEC.is_namespace(t.value)

        if not self.has_namespace and is_namespace_token:
            t.type = "NAMESPACE"
            self.has_namespace = True
        else:
            # We've already seen a NAMESPACE token, or the namespace is implied to be 'model' and
            # the user skipped straight to the FIELD token.
            if is_namespace_token:
                LOGGER.warning(
                    f"Field token '{t.value}' is also the name of a namespace. Ensure that this is "
                    f"what you want."
                )

            if not self.has_namespace:
                LOGGER.info("Assuming namespace is 'model'.")

            t.type = "FIELD"
            self.push_state(KatParameterLEX)

        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (
                f"Instruction namespace or field '{command}' unrecognised",
                self.lineno,
                self.index,
            )
        )
        self.index += len(command)
        return t


class KatParameterLEX(Lexer):
    tokens = {
        REFERENCE,
        FUNCTION,
        CONSTANT,
        KEYWORD,
        ACTION,
        PARAMETER,
        PLUS,
        MINUS,
        TIMES,
        DIVIDE,
        COMMA,
        SQUOTE,
        DQUOTE,
        LPAREN,
        RPAREN,
        LBRACKET,
        RBRACKET,
        NUMBER,
    }

    literals = {"="}

    TIMES = r"\*"
    DIVIDE = r"\/"
    COMMA = r"\,"
    REFERENCE = r"&[a-zA-Z_][a-zA-Z0-9_.]*\b"

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")
        if not self.nesting:
            # Only yield a NEWLINE token and return to the lower state if we're outside of brackets.
            self.pop_state()
            self.has_namespace = False
            return t

    @_(r"\'")
    def SQUOTE(self, t):
        self.push_state(KatSingleQuoteStringLEX)
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        self.push_state(KatDoubleQuoteStringLEX)
        return t

    @_(r"\(")
    def LPAREN(self, t):
        self.nesting.append(("(", self.lineno))
        return t

    @_(r"\)")
    def RPAREN(self, t):
        try:
            assert self.nesting.pop()[0] == "("
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ')'", self.lineno, self.index))
        return t

    @_(r"\[")
    def LBRACKET(self, t):
        self.nesting.append(("[", self.lineno))
        return t

    @_(r"\]")
    def RBRACKET(self, t):
        try:
            assert self.nesting.pop()[0] == "["
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ']'", self.lineno, self.index))
        return t

    # Number token including scientific notation, float, or +/- inf.
    @_(
        r"(\B[+-])?inf\b",
        r"(\B[+-])?(\d+\.\d*|\d*\.\d+|\d+)(([eE][+-]?)?\d*\.?\d*)?j?([pnumkMGT])?\b",
    )
    def NUMBER(self, t):
        if re.match(".*[pnumkMGT]$", t.value):
            t.value = t.value.replace("p", "e-12")
            t.value = t.value.replace("n", "e-9")
            t.value = t.value.replace("u", "e-6")
            t.value = t.value.replace("m", "e-3")
            t.value = t.value.replace("k", "e3")
            t.value = t.value.replace("M", "e6")
            t.value = t.value.replace("G", "e9")
            t.value = t.value.replace("T", "e12")

        if "j" in t.value:
            t.value = complex(t.value)
        else:
            t.value = float(t.value)
            if t.value.is_integer():
                t.value = int(t.value)
        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"-")
    def MINUS(self, t):
        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"\+")
    def PLUS(self, t):
        return t

    # Since this uses quite a generic expression, this is last.
    @_(r"\b[a-zA-Z_][a-zA-Z0-9_.]*\b")
    def ID(self, t):
        if t.value in KATSPEC.keywords:
            t.type = "KEYWORD"
        elif t.value in KATSPEC.functions:
            t.value = KATSPEC.functions[t.value]
            t.type = "FUNCTION"
        elif t.value in KATSPEC.constants:
            t.value = KATSPEC.constants[t.value]
            t.type = "CONSTANT"
        elif t.value in KATSPEC.actions:
            t.type = "ACTION"
        else:
            t.type = "PARAMETER"
        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (f"Parameter '{command}' unrecognised", self.lineno, self.index)
        )
        self.index += len(command)
        return t


class KatSingleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, SQUOTE}

    # Match any string except unescaped single quotes.
    @_(r"(\\\'|[^'\n\r])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\r", "\r")
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\'")
    def SQUOTE(self, t):
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f"Extraneous ' in string", self.lineno, self.index))
        self.index += len(t.value)
        return t


class KatDoubleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, DQUOTE}

    # Match any string except unescaped double quotes.
    @_(r"(\\\"|[^\"\n\r])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\r", "\r")
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f'Extraneous " in string', self.lineno, self.index))
        self.index += len(t.value)
        return t
