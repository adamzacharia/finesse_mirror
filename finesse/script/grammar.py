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
    "u-": _spec.functions["neg"],  # Note: only used for expr with UMINUS.
}


class BaseClosure(metaclass=abc.ABCMeta):
    """Abstract base closure for containing an intermediate representation of a Finesse object \
    for later resolving.

    Concrete classes should implement `_to_model_obj`, accepting a :class:`.Model` as the only
    argument, and returning a relevant Finesse object.
    """

    def __call__(self, model):
        return self._to_model_obj(model)

    @abc.abstractmethod
    def _to_model_obj(self, model):
        raise NotImplementedError


class StringClosure(BaseClosure, metaclass=abc.ABCMeta):
    """Abstract closure for strings defined in kat-script to model objects.

    Instances of this class can be called with a model to return the model object reference.

    Parameters
    ----------
    string : str
        A string taken from kat-script that should be used to find the Finesse object, such as
        m1.p2.o in the case of a :class:`.ModelParameterClosure`.
    """

    def __init__(self, string):
        # Copy the string explicitly to avoid reference issues.
        self.string = str(string)

    @property
    def pieces(self):
        return self.string.split(".")

    def _param(self, model):
        """Starting at the component name, drill down to the referenced field."""
        element = self.pieces[0]

        try:
            param = model.elements[element]
        except KeyError as e:
            # A non-existent parameter has been referenced.
            raise ValueError(
                f"Element '{element}' does not exist in the model "
                f"(trying to access '{self.string}')"
            ) from e

        for attr in self.pieces[1:]:
            param = getattr(param, attr)

        return param

    def __repr__(self):
        # Used for tests, such as `tests/unit/script/parser/syntax/conftest.py`.
        return ".".join(self.pieces)


class ModelParameterClosure(StringClosure):
    """Closure for strings that should resolve to Finesse model parameters."""

    def _to_model_obj(self, model):
        return self._param(model)


class ModelParameterReferenceClosure(StringClosure):
    """Closure for strings that should resolve to Finesse model parameter references."""

    def __init__(self, string):
        super().__init__(string.lstrip("&"))

    def _to_model_obj(self, model):
        param = self._param(model)

        try:
            # If the param is a :class:`.Parameter`, return its :class:`.ParameterRef`.
            param = param.ref
        except AttributeError:
            pass

        return param

    def __repr__(self):
        # Used for tests, such as `tests/unit/script/parser/syntax/conftest.py`.
        return f'&{".".join(self.pieces)}'


class FunctionClosure(BaseClosure):
    """Closure for kat-script expressions that should resolve to Finesse symbolic functions.

    Parameters
    ----------
    function : callable
        A function that accepts a :class:`.Model` as its only argument and returns an
        :class:`.element.Operation`.
    """

    def __init__(self, function):
        self.function = function

    def _to_model_obj(self, model):
        return self.function(model)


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
        return ModelParameterClosure(p[0])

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
            # This expression has no references to other objects - eagerly evaluate.
            return operation(lhs, rhs)

        if not callable(lhs):
            return FunctionClosure(lambda model: operation(lhs, rhs(model)))

        if not callable(rhs):
            return FunctionClosure(lambda model: operation(lhs(model), rhs))

        return FunctionClosure(lambda model: operation(lhs(model), rhs(model)))

    @_("MINUS expr %prec UMINUS")
    def expr(self, p):
        operation = _OPERATOR_SYMBOL_MAP["u-"]
        rhs = p[1]

        if not callable(rhs):
            return operation(rhs)

        return FunctionClosure(lambda model: operation(rhs(model)))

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
        return ModelParameterReferenceClosure(p[0])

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
