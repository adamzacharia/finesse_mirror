# flake8: noqa

"""Finesse kat-script parser."""

import logging
import re
import operator
from collections import defaultdict

import numpy as np
from sly import Lexer, Parser

from .. import Model
from ..exceptions import KatParserError
from .base import BaseKatParser
from .spec import KatSpec

LOGGER = logging.getLogger(__name__)


class KatParser(BaseKatParser):
    """Kat script lexer, parser and builder.

    Notes
    -----
    This object should not maintain any model- or component-specific state.
    """

    def __init__(self):
        super().__init__()
        self.text = None

        self._lex = _KatLEX
        self._yacc = _KatYACC

    def _do_parse(self, text, model):
        """Parses kat code into a model.

        Parameters
        ----------
        text : str
            String containing the kat code to be parsed.

        model : :class:`.Model`, optional
            Model object to add components to. If not specified, a new model will be created.

        Returns
        -------
        :class:`.Model`
            The constructed model.

        Raises
        ------
        KatParserError
            If an error occurs during parsing.
        """
        lexer = self._lex()
        parser = self._yacc()

        # As we have no way of detecting EOF and calling pop_state() from
        # within the component lexer, we must ensure that all files end in a
        # newline
        self.text = f"{text}\n"

        tokens = lexer.tokenize(self.text)
        parser.parse(tokens)

        errors = sorted(lexer.errors + parser.errors, key=lambda tup: tup[1])
        if len(errors) > 0:
            raise KatParserError.with_lines_and_columns(errors, self.text)

        if model is not None:
            LOGGER.info(f"Parsing into existing model {model}.")
        else:
            model = Model()

        return self._build(parser, model)

    def _build(self, parser, model):
        """Constructs a new model or appends to an existing model using the parsed kat code."""

        def resolve_ports(model, args, kwargs):
            for i, v in enumerate(args):
                if isinstance(v, str) and "." in v:
                    for i_k, i_v in imports.items():
                        if v.startswith(i_k):
                            v = i_v + v[len(i_k) :]
                            break
                    port = model.elements[v.split(".")[0]]
                    for attr in v.split(".")[1:]:
                        port = getattr(port, attr)
                    args[i] = port

            for k, v in kwargs.items():
                if isinstance(v, str) and "." in v:
                    for i_k, i_v in imports.items():
                        if v.startswith(i_k):
                            v = i_v + v[: len(i_k)]
                            break
                    port = model.elements[v.split(".")[0]]
                    for attr in v.split(".")[1:]:
                        port = getattr(port, attr)
                    kwargs[k] = port

        def resolve_parameters(model, args, kwargs):
            for i, v in enumerate(args):
                if callable(v):
                    args[i] = v(model, imports)
                    try:
                        args[i] = args[i].parameter
                    except AttributeError:
                        pass

            for k, v in kwargs.items():
                if callable(v):
                    kwargs[k] = v(model, imports).parameter
                    try:
                        kwargs[k] = kwargs[k].parameter
                    except AttributeError:
                        pass

        # Loop over available namespaces in the order they are defined (denotes priority) and
        # execute these instructions in the model.
        for namespace, spec_fields in KatSpec.PARSER_MAP.items():
            if namespace not in parser.instructions:
                continue

            for field, (args, kwargs, lineno) in parser.instructions[namespace].items():
                if isinstance(spec_fields, dict):
                    # Only the dict keys are supported as FIELD.
                    if field not in spec_fields:
                        raise KatParserError.with_lines_and_columns(
                            (
                                (
                                    f"'{field}' is not a supported field of namespace "
                                    f"'{namespace}'",
                                    lineno,
                                    None,
                                )
                            ),
                            self.text,
                        )

                    spec = spec_fields[field]
                else:
                    spec = spec_fields

                resolve_ports(model, args, kwargs)

                try:
                    spec.execute(model, field, *args, **kwargs)
                except Exception as e:
                    # Raise exception with bad line.
                    raise KatParserError.with_parsed_instruction(
                        e, namespace, lineno, self.text
                    ) from e

        return model


class _KatLEX(Lexer):
    """Kat lexer, default state."""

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

    @_(r"[a-zA-Z_][a-zA-Z0-9_]*\b")
    def ID(self, t):
        if t.value == "submodel":
            # Parse submodel.
            # Allow "submodel name script.kat" and "submodel name ( text )".
            raise NotImplementedError
        elif t.value in KatSpec.PARSER_MAP:
            t.type = "NAMESPACE"
        else:
            LOGGER.info("Assuming namespace is 'model'.")
            t.type = "FIELD"
            self.push_state(_KatParameterLEX)
        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (f"Instruction '{command}' unrecognised", self.lineno, self.index)
        )
        self.index += len(command)
        return t


class _KatParameterLEX(Lexer):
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

    CONSTANT = "|".join(KatSpec.CONSTANTS)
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
        self.push_state(_KatSingleQuoteStringLEX)
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        self.push_state(_KatDoubleQuoteStringLEX)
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


class _KatSingleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, SQUOTE}

    # Match any string except unescaped single quotes.
    @_(r"(\\\'|[^\'])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\'")
    def SQUOTE(self, t):
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f"Extraneous '", self.lineno, self.index))
        self.index += len(t.value)
        return t


class _KatDoubleQuoteStringLEX(Lexer):
    tokens = {UNESCAPED_STRING, DQUOTE}

    # Match any string except unescaped double quotes.
    @_(r"(\\\"|[^\"])+")
    def UNESCAPED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\", "")
        return t

    @_(r"\"")
    def DQUOTE(self, t):
        self.pop_state()
        return t

    def error(self, t):
        self.errors.append((f'Extraneous "', self.lineno, self.index))
        self.index += len(t.value)
        return t


class _KatYACC(Parser):
    # Silence shift/reduce conflict warning
    # log = logging.getLogger()
    # log.setLevel(logging.ERROR)

    debugfile = "parser.out"

    # Note: TOKEN_MAP and LITERALS are not part of SLY. These are used by :class:`.KatGenerator`.
    tokens = set.union(
        _KatLEX.tokens,
        _KatParameterLEX.tokens,
        _KatSingleQuoteStringLEX.tokens,
        _KatDoubleQuoteStringLEX.tokens,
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
        self.instructions = defaultdict(dict)
        self.errors = []

    @_("statement NEWLINE", "input statement NEWLINE")
    def input(self, p):
        namespace, field, args, kwargs = p.statement

        if namespace in self.instructions and field in self.instructions[field]:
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
            # Assume the default namespace.
            namespace = "model"
        else:
            namespace = p.NAMESPACE

        return (namespace, *p.field_and_params)

    @_("FIELD params", "FIELD LPAREN params RPAREN")
    def field_and_params(self, p):
        return (p.FIELD, *p.params)

    # Break these out into separate functions for simplicity...
    @_("value_list", "key_value_dict", "empty")
    def params(self, p):
        args = []
        kwargs = {}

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
        pass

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
