# flake8: noqa

"""Finesse kat-script grammar definition."""

import operator
from collections import defaultdict
import logging

from sly import Parser

from finesse.script.spec import KatSpec
from finesse.script.lexer import (
    KatLEX,
    KatParameterLEX,
    KatSingleQuoteStringLEX,
    KatDoubleQuoteStringLEX,
)

KATSPEC = KatSpec()

# Operator symbols to Finesse operator objects.
_OPERATOR_SYMBOL_MAP = {
    "+": KATSPEC.operators["__add__"],
    "-": KATSPEC.operators["__sub__"],
    "*": KATSPEC.operators["__mul__"],
    "/": KATSPEC.operators["__truediv__"],
}


class KatYACC(Parser):
    # Silence shift/reduce conflict warning.
    log = logging.getLogger()
    log.setLevel(logging.ERROR)

    # Grab the tokens this parser uses from the various tokenisers.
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

    def __init__(self):
        self.instructions = defaultdict(dict)
        self.errors = []

    @_("statement NEWLINE", "input statement NEWLINE")
    def input(self, p):
        namespace, field, args, kwargs = p.statement

        if namespace in self.instructions and field in self.instructions[namespace]:
            self.errors.append(
                (
                    f"Duplicate field '{field}' in namespace '{namespace}'.",
                    p.lineno,
                    None,
                )
            )

        self.instructions[namespace][field] = args, kwargs, p.lineno

    @_("field_and_params", "NAMESPACE field_and_params")
    def statement(self, p):
        if len(p) == 1:
            # Work out the namespace using the FIELD token.
            namespace = KATSPEC.determine_namespace(p.field_and_params[0])
        else:
            namespace = p.NAMESPACE

        return (namespace, *p.field_and_params)

    @_("FIELD params", "FIELD LPAREN params RPAREN")
    def field_and_params(self, p):
        return (p.FIELD, *p.params)

    @_("empty")
    def params(self, p):
        return [], {}

    @_("value_list")
    def params(self, p):
        return p[0], {}

    @_("key_value_dict")
    def params(self, p):
        return [], p[0]

    @_("value_list key_value_dict")
    def params(self, p):
        return p[0], p[1]

    @_("NUMBER", "CONSTANT")
    def expr(self, p):
        return p[0]

    @_("value", "value_list value")
    def value_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[1])
        return p[0]

    @_("KEYWORD", "PARAMETER", "action", "string", "expr", "array")
    def value(self, p):
        return p[0]

    @_("key_value_dict key_value_dict")
    def key_value_dict(self, p):
        p[0].update(p[1])
        return p[0]

    @_("PARAMETER '=' value")
    def key_value_dict(self, p):
        return {p.PARAMETER: p.value}

    @_("ACTION params", "ACTION LPAREN params RPAREN")
    def action(self, p):
        return (p.ACTION, p.params)

    @_(
        "SQUOTE SQUOTE",
        "DQUOTE DQUOTE",
        "SQUOTE UNESCAPED_STRING SQUOTE",
        "DQUOTE UNESCAPED_STRING DQUOTE",
    )
    def string(self, p):
        try:
            string = getattr(p, "UNESCAPED_STRING")
        except KeyError:
            string = ""
        return string

    @_(
        "expr PLUS expr", "expr MINUS expr", "expr TIMES expr", "expr DIVIDE expr",
    )
    def expr(self, p):
        operation = _OPERATOR_SYMBOL_MAP[p[1]]
        lhs = p[0]
        rhs = p[2]

        if not callable(lhs) and not callable(rhs):
            return operation(lhs, rhs)

        if not callable(lhs):
            return lambda model: operation(lhs, rhs(model))

        if not callable(rhs):
            return lambda model: operation(lhs(model), rhs)

        return lambda model: operation(lhs(model), rhs(model))

    @_("MINUS expr %prec UMINUS")
    def expr(self, p):
        rhs = p[1]
        if not callable(rhs):
            return -rhs
        return lambda model: -rhs(model)

    @_("PLUS expr")
    def expr(self, p):
        return p.expr

    @_("LPAREN expr RPAREN")
    def expr(self, p):
        return p[1]

    @_("FUNCTION LPAREN expr_list RPAREN")
    def expr(self, p):
        expr_list = p.expr_list
        fn = p[0]

        if all([not callable(expr) for expr in expr_list]):
            return fn(*expr_list)

        return lambda model: fn(*[expr(model) for expr in expr_list])

    @_("REFERENCE")
    def expr(self, p):
        ref = p[0]

        def fn(model, ref):
            param = ref.lstrip("&")
            words = param.split(".")

            for i in range(1, len(words) + 1):
                p = ".".join(words[:i])

            comp = model.elements[param.split(".")[0]]

            for attr in param.split(".")[1:]:
                comp = getattr(comp, attr)

            try:
                return comp.ref
            except AttributeError:
                return comp

        return lambda model: fn(model, ref)

    @_("expr", "expr_list COMMA expr")
    def expr_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[2])
        return p[0]

    @_("LBRACKET number_list RBRACKET")
    def array(self, p):
        # Already a list.
        return p[1]

    @_("NUMBER", "array", "number_list COMMA NUMBER", "number_list COMMA array")
    def number_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[2])
        return p[0]

    @_("")
    def empty(self, p):
        pass

    def error(self, p):
        if p is None:
            self.errors.append(("Unexpected end of file", None, None))
            return
        elif p.type == "ERROR":
            return

        value = p.value

        if isinstance(value, str) and value.splitlines():
            # This is a newline.
            msg = f"Got unexpected newline"
        else:
            msg = f"Got unexpected token {value} of type {p.type}"

        self.errors.append((msg, p.lineno, p.index))
