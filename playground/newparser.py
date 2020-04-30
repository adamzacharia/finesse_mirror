# flake8: noqa

import operator
import logging
import re
import numpy as np
from sly import Lexer, Parser
from finesse.script.spec import KatSpec


LOGGER = logging.getLogger(__name__)


class KatParser:
    def parse(self, text):
        lexer = KatLEX()
        parser = KatYACC()

        print(f"Parsing {text}")

        # As we have no way of detecting EOF and calling pop_state() from
        # within the component lexer, we must ensure that all files end in a
        # newline
        self.text = f"{text}\n"

        # for token in lexer.tokenize(self.text):
        #    print(token)

        tokens = lexer.tokenize(self.text)
        parser.parse(tokens)

        errors = sorted(lexer.errors + parser.errors, key=lambda tup: tup[1])
        if len(errors) > 0:
            print("Errors:")
            print(errors)
            return


class KatLEX(Lexer):
    tokens = {NAMESPACE, FIELD, NEWLINE}

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    def __init__(self):
        self.nesting = []
        self.errors = []

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")
        # return t

    @_(r"[a-zA-Z_][a-zA-Z0-9_]*\b")
    def ID(self, t):
        if t.value == "submodel":
            # Parse submodel.
            # Allow "submodel script.kat" and "submodel ( text )".
            raise NotImplementedError
        elif t.value in ("modulator", "model", "laser", "bs", "m"):
            t.type = "NAMESPACE"
        else:
            # Assume the namespace is "model".
            LOGGER.info("Assuming namespace is 'model'.")
            t.type = "FIELD"
            # print("Entering parameter state from base state")
            self.push_state(KatParameterLEX)
        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (f"Instruction '{command}' unrecognised", self.lineno, self.index)
        )
        self.index += len(command)
        return t


class KatParameterLEX(Lexer):
    tokens = {
        CONSTANT,
        FUNCTION_NAME,
        REFERENCE,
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

    CONSTANT = "lin|log|am|pm"
    FUNCTION_NAME = "cos|sin"
    REFERENCE = "&[a-zA-Z_][a-zA-Z0-9_.]*"
    PARAMETER = "[a-zA-Z_][a-zA-Z0-9_.]*"
    PLUS = r"\+"
    MINUS = r"\-"
    TIMES = r"\*"
    DIVIDE = r"\/"
    COMMA = r"\,"

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")
        if not self.nesting:
            # Only yield a NEWLINE token and return to the lower state if we're outside of brackets.
            # print("Popping from parameter state")
            self.pop_state()
            return t

    @_(r"\'")
    def SQUOTE(self, t):
        # print("Entering single quote state from parameter state")
        self.push_state(KatSingleQuoteStringLEX)
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        # print("Entering double quote state from parameter state")
        self.push_state(KatDoubleQuoteStringLEX)
        return t

    @_(r"\(")
    def LPAREN(self, t):
        self.nesting.append(("(", self.lineno))
        # self.push_state(KatParameterLEX)
        return t

    @_(r"\)")
    def RPAREN(self, t):
        try:
            assert self.nesting.pop()[0] == "("
            # self.pop_state()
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
    @_(r"[+-]?inf", r"[+-]?(\d+\.\d*|\d*\.\d+|\d+)([eE]-?\d*\.?\d*)?j?([pnumkMGT])?")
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

        # Check for numbers ending in "e", like "1e", which Python's float cannot handle.
        if t.value.endswith("e"):
            t.value += "0"

        if "j" in t.value:
            t.value = complex(t.value)
        else:
            t.value = float(t.value)
            if t.value.is_integer():
                t.value = int(t.value)
        return t


class KatSingleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, SQUOTE}

    # Match any string except unescaped single quotes.
    @_(r"(\\\'|[^'\n])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\'")
    def SQUOTE(self, t):
        # print("Popping from single quote state")
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f"Extraneous '", self.lineno, self.index))
        self.index += len(t.value)
        return t


class KatDoubleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, DQUOTE}

    # Match any string except unescaped double quotes.
    @_(r"(\\\"|[^\"\n])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        # print("Popping from single quote state")
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f'Extraneous "', self.lineno, self.index))
        self.index += len(t.value)
        return t


class KatYACC(Parser):
    debugfile = "newparser.out"

    tokens = set.union(
        KatLEX.tokens,
        KatParameterLEX.tokens,
        KatSingleQuoteStringLEX.tokens,
        KatDoubleQuoteStringLEX.tokens,
    )

    literals = {"="}

    precedence = (
        ("left", "RPAREN"),
        ("left", "PLUS", "MINUS"),
        ("left", "TIMES", "DIVIDE"),
        ("right", "UMINUS"),
    )

    _operators = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.truediv,
    }

    _functions = {
        "cos": np.cos,
        "sin": np.sin,
    }

    def __init__(self):
        self.components = []
        self.commands = []
        self.actions = []
        self.errors = []

    @_("statement NEWLINE", "input statement NEWLINE")
    def input(self, p):
        print("Statement", p.statement)

    @_("field_and_params", "NAMESPACE field_and_params")
    def statement(self, p):
        namespace = getattr(p, "NAMESPACE", "model")
        return f"{namespace} {p.field_and_params}"

    @_("FIELD params", "FIELD LPAREN params RPAREN")
    def field_and_params(self, p):
        return f"{p.FIELD} {p.params}"

    @_("value_list", "key_value_dict", "empty")
    def params(self, p):
        args = None
        kwargs = None

        try:
            if p.type == "empty":
                return args, kwargs
        except KeyError:
            # No type.
            pass

        if isinstance(p[0], list):
            args = p[0]
        elif isinstance(p[0], dict):
            kwargs = p[0]

        return args, kwargs

    @_("value_list COMMA key_value_dict")
    def params(self, p):
        return p[0], p[2]

    @_("value", "value_list COMMA value")
    def value_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[2])
        return p[0]

    @_("CONSTANT", "string", "expr", "array")
    def value(self, p):
        return p[0]

    @_("key_value_dict COMMA key_value_dict")
    def key_value_dict(self, p):
        p[0].update(p[2])
        return p[0]

    @_("PARAMETER '=' value")
    def key_value_dict(self, p):
        return {p.PARAMETER: p.value}

    @_("SQUOTE UNESCAPED_STRING SQUOTE", "DQUOTE UNESCAPED_STRING DQUOTE")
    def string(self, p):
        return p.UNESCAPED_STRING

    @_(
        "expr PLUS expr", "expr MINUS expr", "expr TIMES expr", "expr DIVIDE expr",
    )
    def expr(self, p):
        operation = self._operators[p[1]]
        lhs = p[0]
        rhs = p[2]
        if not callable(lhs) and not callable(rhs):
            return operation(lhs, rhs)
        if not callable(lhs):
            return lambda model, mapping: operation(lhs, rhs(model, mapping))
        if not callable(rhs):
            return lambda model, mapping: operation(lhs(model, mapping), rhs)
        return lambda model, mapping: operation(
            lhs(model, mapping), rhs(model, mapping)
        )

    @_("MINUS expr %prec UMINUS")
    def expr(self, p):
        rhs = p[1]
        if not callable(rhs):
            return -rhs
        return lambda model, mapping: -rhs(model, mapping)

    @_("PLUS expr")
    def expr(self, p):
        return p.expr

    @_("LPAREN expr RPAREN")
    def expr(self, p):
        return p[1]

    @_("FUNCTION_NAME LPAREN expr RPAREN")
    def expr(self, p):
        expr = p.expr
        fn = self._functions[p[0]]
        if not callable(expr):
            return fn(expr)
        return lambda model, mapping: fn(expr(model, mapping))

    @_("NUMBER")
    def expr(self, p):
        return p[0]

    @_("REFERENCE")
    def expr(self, p):
        ref = p[0]

        def fn(model, mapping, ref):
            param = ref.lstrip("&")
            words = param.split(".")
            for i in range(1, len(words) + 1):
                p = ".".join(words[:i])
                if p in mapping:
                    param = ".".join([mapping[p], *words[i:]])
                    break
            comp = model.elements[param.split(".")[0]]
            for attr in param.split(".")[1:]:
                comp = getattr(comp, attr)
            try:
                return comp.ref
            except AttributeError:
                return comp

        return lambda model, mapping: fn(model, mapping, ref)

    @_("LBRACKET number_list RBRACKET")
    def array(self, p):
        # Already a list.
        return p[1]

    @_("LBRACKET NUMBER RBRACKET", "LBRACKET array RBRACKET")
    def array(self, p):
        return [p[1]]

    @_(
        "LBRACKET array COMMA NUMBER RBRACKET",
        "LBRACKET array COMMA number_list RBRACKET",
        "LBRACKET array COMMA array RBRACKET",
    )
    def array(self, p):
        return [p[1], p[3]]

    @_("NUMBER", "number_list COMMA NUMBER")
    def number_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[2])
        return p[0]

    @_("")
    def empty(self, p):
        print("Empty")

    def error(self, p):
        if p is None:
            self.errors.append(("Unexpected end of file", None, None))
            return
        elif p.type == "ERROR":
            return

        value = p.value
        if isinstance(value, str) and value.splitlines():
            value = f"'{value}'"

        msg = f"Got unexpected token {value} of type {p.type}"
        self.errors.append((msg, p.lineno, p.index))


if __name__ == "__main__":
    parser = KatParser()

    # Tests
    parser.parse("model lambda 1550e-9")
    parser.parse("model maxtem 5")
    parser.parse('model modes "odd"')
    parser.parse("model modes [0, 1], [1, 0]")
    parser.parse("model modes maxtem=5")
    parser.parse("model modes maxtem=5, lambda=1550e-9, stuff=[1, 2, 3]")
    parser.parse("model modes [0, 1], [1, 0], maxtem=5")
    parser.parse(r'model modes name="thing\"thing\""')
    parser.parse("laser l1")
    parser.parse("laser l1 ()")
    parser.parse("laser l1 (((5))), (((3))), lambda=1550e-9")
    parser.parse("laser l1 maxtem=5, lambda=1550e-9, h=5")
    parser.parse("laser l1 (maxtem=5, lambda=1550e-9, h=5)")
    parser.parse("laser l1 cos(2*&l1.P)")
    parser.parse("laser l1 -10, +10")
    parser.parse("modulator mod1 (10, 0.1, lin)")
    parser.parse(
        r"""model modes name='thing\'
            thing'"""
    )
    parser.parse(
        r"""model modes name="thing\"
            thing" """
    )
    parser.parse(r"""model modes name="thing\"\nthing" """)

    # parser.parse(input("Input > "))
