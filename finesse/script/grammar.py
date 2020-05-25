# flake8: noqa

"""Finesse kat-script grammar definition."""

import abc
import operator
from collections import defaultdict
import logging

from sly import Parser

from .spec import KatSpec
from .lexer import KatLexer, KatParameterLexer
from ..utilities.misc import option_list

LOGGER = logging.getLogger(__name__)


# TODO: use special log formatter here?
def _do_log(name, p, ret=None):
    if not LOGGER.isEnabledFor(logging.DEBUG):
        return

    prods = []

    for prod, value in zip(p._namemap, p):
        value = str(value)
        value = value.replace("\n", r"\n")
        prods.append(f"{prod}={value}")

    funcstr = f"{name}({', '.join(prods)})"
    ws = " " * (60 - len(funcstr))
    retstr = f"-> {ret}" if ret is not None else ""

    LOGGER.debug(f"parser: {funcstr}{ws}{retstr}")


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

    debugfile = "parser.out"

    # Grab the tokens this parser uses from the various tokenisers.
    tokens = set.union(
        KatLexer.tokens, KatParameterLexer.tokens, ("MULTILINESTART", "MULTILINEEND")
    )

    literals = {"="}

    # Precedence order, lowest to highest, with associativity direction.
    precedence = (
        ("left", "PLUS", "MINUS"),
        ("left", "TIMES", "DIVIDE", "FLOORDIVIDE"),
        # We choose the convention that serial exponentiation goes right to left:
        # https://en.wikipedia.org/wiki/Order_of_operations#Serial_exponentiation.
        ("right", "POWER"),
        ("right", "UMINUS"),
        ("left", "RPAREN", "RBRACKET"),
    )

    def __init__(self):
        self.instructions = defaultdict(dict)
        self.errors = []

        self._kat_spec = KatSpec()

    @_(
        "statement NEWLINE", "input statement NEWLINE",
    )
    def input(self, p):
        _do_log("input", p)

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

    @_("field_and_params", "NAMESPACE WHITESPACE field_and_params")
    def statement(self, p):
        _do_log("statement", p)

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

    @_(
        "FIELD empty",
        "FIELD WHITESPACE params",
        "FIELD MULTILINESTART params MULTILINEEND",
        "FIELD WHITESPACE MULTILINESTART params MULTILINEEND",
        # Allow thing() and thing ().
        "FIELD LPAREN empty RPAREN",
        "FIELD WHITESPACE LPAREN empty RPAREN",
    )
    def field_and_params(self, p):
        # We provide the lineno explicitly here because `statement` doesn't necessarily have a
        # terminal, and SLY doesn't track the lineno of non-terminals.
        try:
            params = p.params
        except KeyError:
            params = [], {}

        ret = p.FIELD, params, p.lineno

        _do_log("field_and_params", p, ret)
        return ret

    @_("empty")
    def params(self, p):
        _do_log("params", p)
        return [], {}

    # @_(
    #     "value",
    #     "key_value_dict",
    #     "params WHITESPACE value",
    #     "params WHITESPACE key_value_dict"
    # )
    # def params(self, p):
    #     if len(p) == 3:
    #         args, kwargs = p[0]

    #         if isinstance(p[2], dict):
    #             kwargs.update(p[2])
    #         else:
    #             args.append(p[2])
    #     else:
    #         if isinstance(p[0], dict):
    #             args = []
    #             kwargs = p[0]
    #         else:
    #             args = [p[0]]
    #             kwargs = {}

    #     ret = args, kwargs

    #     _do_log("params", p, ret)
    #     return ret

    @_("value_list", "key_value_dict", "value_list WHITESPACE key_value_dict")
    def params(self, p):
        if len(p) == 1:
            if isinstance(p[0], dict):
                ret = [], p[0]
            else:
                ret = p[0], {}
        else:
            ret = p[0], p[2]

        _do_log("params", p, ret)
        return ret

    @_("NUMBER", "CONSTANT")
    def expr(self, p):
        ret = p[0]
        _do_log("expr", p, ret)
        return ret

    @_("value", "value_list WHITESPACE value")
    def value_list(self, p):
        if len(p) == 1:
            ret = [p[0]]
        else:
            ret = list(p[0])  # Copy.
            ret.append(p[2])

        _do_log("value_list", p, ret)
        return ret

    @_(
        "KEYWORD",
        "ID",
        "NONE",
        "BOOLEAN",
        "SINGLE_QUOTED_STRING",
        "DOUBLE_QUOTED_STRING",
        "action",
        "expr",
        "array",
    )
    def value(self, p):
        ret = p[0]
        _do_log("value", p, ret)
        return ret

    @_("PARAMETER")
    def value(self, p):
        """Convert a parameter like m1.p2.o to a lambda function that resolves to model.m1.p2.o."""
        ret = ModelParameterClosure(p[0])
        _do_log("value", p, ret)
        return ret

    @_("key_value_dict WHITESPACE key_value_dict")
    def key_value_dict(self, p):
        ret = p[0]
        ret.update(p[2])
        _do_log("key_value_dict", p, ret)
        return ret

    @_(
        "ID '=' value",
        "KEYWORD '=' value",  # Allow keywords to be kwarg keys. https://chat.ligo.org/ligo/pl/u4bwwuxknfra8rnjuwrrxzz5do.
    )
    def key_value_dict(self, p):
        ret = {p[0]: p.value}
        _do_log("key_value_dict", p, ret)
        return ret

    @_(
        "ACTION WHITESPACE params",
        "ACTION MULTILINESTART params MULTILINEEND",
        "ACTION WHITESPACE MULTILINESTART params MULTILINEEND",
        # Allow action() and action ().
        "ACTION LPAREN empty RPAREN",
        "ACTION WHITESPACE LPAREN empty RPAREN",
    )
    def action(self, p):
        try:
            params = p.params
        except KeyError:
            params = [], {}

        ret = p.ACTION, params
        _do_log("action", p, ret)
        return ret

    @_(
        "expr PLUS expr",
        "expr MINUS expr",
        "expr TIMES expr",
        "expr DIVIDE expr",
        "expr FLOORDIVIDE expr",
        "expr POWER expr",
    )
    def expr(self, p):
        lhs = p.expr0
        rhs = p.expr1
        operation = self._kat_spec.operators[p[1]]

        if not callable(lhs) and not callable(rhs):
            # This expression has no references to other objects - eagerly evaluate.
            ret = operation(lhs, rhs)
        elif not callable(lhs):
            ret = FunctionClosure(lambda model: operation(lhs, rhs(model)))
        elif not callable(rhs):
            ret = FunctionClosure(lambda model: operation(lhs(model), rhs))
        else:
            ret = FunctionClosure(lambda model: operation(lhs(model), rhs(model)))

        _do_log("expr", p, ret)
        return ret

    # @_(
    #     # +
    #     "expr PLUS expr",
    #     "expr WHITESPACE PLUS expr",
    #     "expr PLUS WHITESPACE expr",
    #     "expr WHITESPACE PLUS WHITESPACE expr",
    #     # -
    #     "expr MINUS expr",
    #     "expr WHITESPACE MINUS expr",
    #     "expr MINUS WHITESPACE expr",
    #     "expr WHITESPACE MINUS WHITESPACE expr",
    #     # *
    #     "expr TIMES expr",
    #     "expr WHITESPACE TIMES expr",
    #     "expr TIMES WHITESPACE expr",
    #     "expr WHITESPACE TIMES WHITESPACE expr",
    #     # /
    #     "expr DIVIDE expr",
    #     "expr WHITESPACE DIVIDE expr",
    #     "expr DIVIDE WHITESPACE expr",
    #     "expr WHITESPACE DIVIDE WHITESPACE expr",
    #     # //
    #     "expr FLOORDIVIDE expr",
    #     "expr WHITESPACE FLOORDIVIDE expr",
    #     "expr FLOORDIVIDE WHITESPACE expr",
    #     "expr WHITESPACE FLOORDIVIDE WHITESPACE expr",
    #     # **
    #     "expr POWER expr",
    #     "expr WHITESPACE POWER expr",
    #     "expr POWER WHITESPACE expr",
    #     "expr WHITESPACE POWER WHITESPACE expr",
    # )
    # def expr(self, p):
    #     lhs = p.expr0
    #     rhs = p.expr1

    #     try:
    #         operation = self._kat_spec.operators[p[1]]
    #     except KeyError:
    #         operation = self._kat_spec.operators[p[2]]

    #     if not callable(lhs) and not callable(rhs):
    #         # This expression has no references to other objects - eagerly evaluate.
    #         ret = operation(lhs, rhs)
    #     elif not callable(lhs):
    #         ret = FunctionClosure(lambda model: operation(lhs, rhs(model)))
    #     elif not callable(rhs):
    #         ret = FunctionClosure(lambda model: operation(lhs(model), rhs))
    #     else:
    #         ret = FunctionClosure(lambda model: operation(lhs(model), rhs(model)))

    #     _do_log("expr", p, ret)
    #     return ret

    @_("MINUS expr %prec UMINUS")
    def expr(self, p):
        rhs = p[1]

        if not callable(rhs):
            ret = -rhs
        else:
            operation = self._kat_spec.functions["neg"]
            ret = FunctionClosure(lambda model: operation(rhs(model)))

        _do_log("expr", p, ret)
        return ret

    @_("PLUS expr")
    def expr(self, p):
        ret = p.expr
        _do_log("expr", p, ret)
        return ret

    @_("LPAREN expr RPAREN")
    def expr(self, p):
        ret = p[1]
        _do_log("expr", p, ret)
        return ret

    @_("FUNCTION LPAREN expr_list RPAREN")
    def expr(self, p):
        expr_list = p.expr_list
        fn = p[0]

        if all([not callable(expr) for expr in expr_list]):
            ret = fn(*expr_list)
        else:
            ret = lambda model: fn(*[expr(model) for expr in expr_list])

        _do_log("expr", p, ret)
        return ret

    @_("REFERENCE")
    def expr(self, p):
        """Convert a reference like &l1.P to a lambda function that resolves to model.l1.P."""
        ret = ModelParameterReferenceClosure(p[0])
        _do_log("expr", p, ret)
        return ret

    @_("expr", "expr_list COMMA expr")
    def expr_list(self, p):
        if len(p) == 1:
            ret = [p[0]]
        else:
            ret = list(p[0])  # Copy.
            ret.append(p[2])

        _do_log("expr_list", p, ret)
        return ret

    @_("LBRACKET RBRACKET", "LBRACKET array_values RBRACKET")
    def array(self, p):
        if len(p) == 2:
            # Empty array.
            ret = []
        else:
            # Already a list.
            ret = p[1]

        _do_log("array", p, ret)
        return ret

    # @_("empty")
    # def array_values(self, p):
    #     ret = []
    #     _do_log("array_values", p, ret)
    #     return ret

    @_("expr", "array", "array_values COMMA expr", "array_values COMMA array")
    def array_values(self, p):
        if len(p) == 1:
            ret = [p[0]]
        else:
            ret = list(p[0])  # Copy.
            ret.append(p[2])

        _do_log("array_values", p, ret)
        return ret

    @_("")
    def empty(self, p):
        _do_log("empty", p)
        pass

    def error(self, t):
        if t is None:
            self.errors.append(("Unexpected end of file", None, None))
            return
        elif t.type == "ERROR":
            return

        value = t.value
        index = t.index

        if isinstance(value, str) and value[0] == "\n":
            # This is a newline.
            msg = f"Got unexpected newline"
        else:
            if t.type == "MULTILINESTART":
                index += 1
                msg = f"Expressions cannot span multiple lines"
            else:
                msg = f"Got unexpected token '{value}' of type {t.type}"

        self.errors.append((msg, t.lineno, index))
