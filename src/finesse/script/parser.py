# flake8: noqa

"""Finesse kat-script parser definition."""

import abc
import operator
import logging

from sly import Parser
from networkx import DiGraph

from .spec import KatSpec, ParsedStatement
from .lexer import KatLexer, KatParameterLexer
from .exceptions import (
    KatParserError,
    KatReferenceError,
    DirectiveNotFoundError,
)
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

    @property
    @abc.abstractmethod
    def targets(self):
        """The names of the elements that this closure contains."""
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
    def targets(self):
        """The names of the elements that this closure contains."""
        return [self.element]

    @property
    def pieces(self):
        return self.string.split(".")

    @property
    def element(self):
        return self.pieces[0]

    def _param(self, model):
        """Convert the string representation of this parameter or element to the model object."""
        try:
            param = model.elements[self.element]
        except KeyError as e:
            # A non-existent parameter has been referenced.
            raise KatReferenceError(self.element, model, self.string) from e

        if len(self.pieces) > 1:
            # Drill down to the referenced field.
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
        # Return the parameter's :class:`.ParameterRef`.
        return self._param(model).ref

    def __repr__(self):
        # Used for tests, such as `tests/unit/script/parser/syntax/conftest.py`.
        return f"&{super().__repr__()}"


class FunctionClosure(BaseClosure):
    """Closure for kat-script expressions that should resolve to Finesse symbolic functions.

    Parameters
    ----------
    function : callable
        A function that accepts a :class:`.Model` as its only argument and returns an
        :class:`.element.Operation`.
    """

    def __init__(self, function, targets):
        self.function = function
        self._targets = targets

    def _to_model_obj(self, model):
        return self.function(model)

    @property
    def targets(self):
        return self._targets


class KatYACC(Parser):
    # Silence shift/reduce conflict warning.
    log = logging.getLogger()
    log.setLevel(logging.ERROR)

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

    def __init__(self, original_text):
        # The original text, used to help write useful error messages.
        self.original_text = original_text

        # Errors during parsing. These are stored in a running list rather than being thrown
        # immediately because some later errors can offer more information than earlier errors, such
        # as a missing closing bracket (where the first error would be the unexpected end of the
        # file). The errors should be added as (error, line, column) tuples.
        self.errors = []

        # The kat script abstract syntax tree.
        self.ast = DiGraph()

        self._kat_spec = KatSpec()

    @_(
        "statement NEWLINE", "input statement NEWLINE",
    )
    def input(self, p):
        _do_log("input", p)

    @_("name_and_params", "PREAMBLE WHITESPACE name_and_params")
    def statement(self, p):
        _do_log("statement", p)

        directive_or_name, (args, kwargs), lineno = p.name_and_params

        if len(p) == 1:
            # This is a nameless instruction.
            directive = directive_or_name
            name = None
        else:
            directive = p.PREAMBLE
            name = directive_or_name

        try:
            statement = ParsedStatement(directive, args, kwargs, lineno, name=name)
        except DirectiveNotFoundError as e:
            # The directive was not recognised. Try to guess what the user meant and give
            # suggestions.
            possibilities = [
                f"'{guess}'"
                for guess in self._kat_spec.match_fuzzy_directive(directive)
            ]

            msg = str(e)

            if possibilities:
                msg += f" Perhaps you meant {option_list(possibilities)}?"

            raise KatParserError.with_syntax_error(
                msg, lineno, None, script=self.original_text
            )
        except Exception as e:
            # Anything else, such as InconsistentDirectiveNamingError.
            raise KatParserError.with_syntax_error(
                e, lineno, None, script=self.original_text
            )

        try:
            # Check if there is already a statement.
            # NOTE: the node might already exist in the AST if it is a dependency of another, but in
            # that case it won't have a statement attached to it yet.
            original_statement = self.ast.nodes[statement.node_name]["statement"]
        except KeyError:
            # This is a unique statement.
            pass
        else:
            # This is a duplicate statement.
            raise KatParserError.with_duplicate_statement(
                statement, original_statement, self.original_text,
            )

        # Add the statement as an AST node.
        self.ast.add_node(statement.node_name, statement=statement)

        # Add references as edges. Note: only named adapters can be referenced.
        for arg in statement.flattened_params():
            if isinstance(arg, BaseClosure):
                for target in arg.targets:
                    # Direction is important for later topological sorting.
                    self.ast.add_edge(target, statement.node_name, closure=arg)

        return statement

    @_(
        "PREAMBLE empty",
        "PREAMBLE WHITESPACE params",
        "PREAMBLE MULTILINESTART params MULTILINEEND",
        "PREAMBLE WHITESPACE MULTILINESTART params MULTILINEEND",
        # Allow thing() and thing ().
        "PREAMBLE LPAREN empty RPAREN",
        "PREAMBLE WHITESPACE LPAREN empty RPAREN",
    )
    def name_and_params(self, p):
        # We provide the lineno explicitly here because `statement` doesn't necessarily have a
        # terminal, and SLY doesn't track the lineno of non-terminals.
        try:
            params = p.params
        except KeyError:
            params = [], {}

        ret = p.PREAMBLE, params, p.lineno

        _do_log("name_and_params", p, ret)
        return ret

    @_("empty")
    def params(self, p):
        _do_log("params", p)
        return [], {}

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

    @_("PARAMETER", "ID")
    def value(self, p):
        """Convert a parameter or ID to a closure that resolves to that model object.

        e.g. m1.p2.o (PARAMETER), REFL_Q (ID).
        """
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

        lhs_is_closure = isinstance(lhs, BaseClosure)
        rhs_is_closure = isinstance(rhs, BaseClosure)

        if not lhs_is_closure and not rhs_is_closure:
            # This expression has no references to other objects - eagerly evaluate.
            ret = operation(lhs, rhs)
        elif not lhs_is_closure:
            ret = FunctionClosure(
                lambda model: operation(lhs, rhs(model)), targets=rhs.targets
            )
        elif not rhs_is_closure:
            ret = FunctionClosure(
                lambda model: operation(lhs(model), rhs), targets=lhs.targets
            )
        else:
            ret = FunctionClosure(
                lambda model: operation(lhs(model), rhs(model)),
                targets=lhs.targets + rhs.targets,
            )

        _do_log("expr", p, ret)
        return ret

    @_("MINUS expr %prec UMINUS")
    def expr(self, p):
        rhs = p[1]

        if not isinstance(rhs, BaseClosure):
            ret = -rhs
        else:
            operation = self._kat_spec.functions["neg"]
            ret = FunctionClosure(
                lambda model: operation(rhs(model)), targets=rhs.targets
            )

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
            # Unexpected end of file. This is probably a lack of closing delimiter, but we want to
            # try to recover by allowing the tokeniser to identify that so we don't throw it
            # immediately.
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
