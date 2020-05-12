# flake8: noqa

"""Finesse kat-script grammar definition."""

import abc
import operator
from collections import defaultdict
import logging

from sly import Parser

from finesse.script.spec import KatSpec
from finesse.script.lexer import KatLEX, KatParameterLEX, KatArrayParameterLEX
from finesse.utilities.misc import option_list


# Operator symbols to Finesse operator objects.
_spec = KatSpec()
_OPERATOR_SYMBOL_MAP = {
    "+": _spec.operators["__add__"],
    "-": _spec.operators["__sub__"],
    "*": _spec.operators["__mul__"],
    "/": _spec.operators["__truediv__"],
    "//": _spec.operators["__floordiv__"],
    "**": _spec.operators["__pow__"],
}


class PathClosure(metaclass=abc.ABCMeta):
    """Closure for resolving paths defined in kat-script to model objects.

    Instances of this class can be called with a model to return the model object reference.

    Parameters
    ----------
    path : str
        The kat-script path such as m1.p2.o in the case of a :class:`.ParameterClosure`.
    """

    def __init__(self, path):
        # Copy the path string explicitly to avoid reference issues.
        self.path = str(path)

    @property
    def pieces(self):
        return self.path.split(".")

    def _param(self, model):
        """Starting at the component name, drill down to the referenced field."""
        element = self.pieces[0]

        try:
            param = model.elements[element]
        except KeyError as e:
            # A non-existent parameter has been referenced.
            raise ValueError(
                f"Element '{element}' does not exist in the model (trying to access '{self.path}')"
            ) from e

        for attr in self.pieces[1:]:
            param = getattr(param, attr)

        return param

    @abc.abstractmethod
    def __call__(self, *args):
        raise NotImplementedError

    def __repr__(self):
        return ".".join(self.pieces)


class ParameterClosure(PathClosure):
    def __call__(self, model):
        return self._param(model)


class ReferenceClosure(PathClosure):
    def __init__(self, path):
        super().__init__(path.lstrip("&"))

    def __call__(self, model):
        param = self._param(model)

        try:
            # If the param is a :class:`.Parameter`, return its :class:`.ParameterRef`.
            param = param.ref
        except AttributeError:
            pass

        return param

    def __repr__(self):
        return f'&{".".join(self.pieces)}'


class KatYACC(Parser):
    # Silence shift/reduce conflict warning.
    log = logging.getLogger()
    log.setLevel(logging.ERROR)

    # Grab the tokens this parser uses from the various tokenisers.
    tokens = set.union(
        KatLEX.tokens, KatParameterLEX.tokens, KatArrayParameterLEX.tokens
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

        self._kat_spec = KatSpec()

    @_("statement NEWLINE", "input statement NEWLINE")
    def input(self, p):
        namespace, field, (args, kwargs), lineno = p.statement

        if namespace in self.instructions and field in self.instructions[namespace]:
            self.errors.append(
                (
                    f"Duplicate field '{field}' in namespace '{namespace}'.",
                    lineno,
                    None,
                )
            )

        self.instructions[namespace][field] = args, kwargs, p.lineno

    @_("field_and_params", "NAMESPACE field_and_params")
    def statement(self, p):
        field, params, lineno = p.field_and_params

        if len(p) == 1:
            try:
                # Work out the namespace using the FIELD token.
                namespace = self._kat_spec.resolve_namespace(field)
            except ValueError as e:
                # The namespace was ambiguous.
                self.errors.append((str(e), lineno, None))
                namespace = None
            else:
                if namespace is None:
                    # The namespace was not found. Try to figure out what the user meant.
                    possibilities = [
                        f"'{guess}'"
                        for guess in self._kat_spec.match_fuzzy_namespace(field)
                    ]

                    if possibilities:
                        suggestions = (
                            f" Perhaps you meant {option_list(possibilities)}?"
                        )
                    else:
                        suggestions = ""

                    msg = f"'{field}' was not recognised as a valid namespace.{suggestions}"

                    self.errors.append((msg, lineno, None))
                    namespace = None
        else:
            namespace = p.NAMESPACE

        return namespace, field, params, lineno

    @_("FIELD params", "FIELD LPAREN params RPAREN")
    def field_and_params(self, p):
        # We provide the lineno explicitly here because `statement` doesn't necessarily have a
        # terminal, and SLY doesn't track the lineno of non-terminals.
        return (p.FIELD, p.params, p.lineno)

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

    @_(
        "KEYWORD",
        "ID",
        "BOOLEAN",
        "SINGLE_QUOTED_STRING",
        "DOUBLE_QUOTED_STRING",
        "action",
        "expr",
        "array",
    )
    def value(self, p):
        return p[0]

    @_("PARAMETER")
    def value(self, p):
        """Convert a parameter like m1.p2.o to a lambda function that resolves to model.m1.p2.o."""
        return ParameterClosure(p[0])

    @_("key_value_dict key_value_dict")
    def key_value_dict(self, p):
        p[0].update(p[1])
        return p[0]

    # Allow keywords to be kwarg keys. https://chat.ligo.org/ligo/pl/u4bwwuxknfra8rnjuwrrxzz5do.
    @_("ID '=' value", "KEYWORD '=' value")
    def key_value_dict(self, p):
        return {p[0]: p.value}

    @_("ACTION params", "ACTION LPAREN params RPAREN")
    def action(self, p):
        return (p.ACTION, p.params)

    @_(
        "expr PLUS expr",
        "expr MINUS expr",
        "expr TIMES expr",
        "expr DIVIDE expr",
        "expr FLOORDIVIDE expr",
        "expr POWER expr",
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
        """Convert a reference like &l1.P to a lambda function that resolves to model.l1.P."""
        return ReferenceClosure(p[0])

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

    @_("empty")
    def number_list(self, p):
        return []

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
