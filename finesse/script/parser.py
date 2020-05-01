# flake8: noqa

"""Finesse kat-script parser."""

import logging
import re
import operator

import numpy as np
from sly import Lexer, Parser

from .. import Model
from ..exceptions import KatParserError
from .base import BaseKatParser
from .spec import Instruction, KatSpec

LOGGER = logging.getLogger(__name__)


class KatParser(BaseKatParser):
    """Kat script lexer, parser and builder.

    Parameters
    ----------
    prefix : str, optional
        String to prefix each constructed component's name with.

    Notes
    -----
    This object should not maintain any model- or component-specific state.
    """

    def __init__(self, prefix=None):
        super().__init__()
        self.prefix = prefix
        self.text = None

        self._lex = _KatLEX
        self._yacc = _KatYACC

    @property
    def parser(self):
        """Get the parser object.

        This is not normally needed by end users. It is currently only used to automatically
        generate kat script syntax documentation.
        """
        return _KatYACC(self.prefix)

    @property
    def grammar(self):
        """Get the parser grammar data structure.

        This is not normally needed by end users. It is currently only used to automatically
        generate kat script syntax documentation.
        """
        return self._yacc(self.prefix)._grammar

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
        parser = self._yacc(self.prefix)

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
                    if self.prefix is not None:
                        v = self.prefix + "_" + v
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
                    if self.prefix is not None:
                        v = self.prefix + "_" + v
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

        imports = {}

        for name, kitten in parser.kittens.items():
            if self.prefix is not None:
                prefix = self.prefix + "_" + name
            else:
                prefix = name
            k = KatParser(prefix)
            k.parse(model=model, **kitten)
            imports.update(k.parser.exports)

        for k, v in parser.exports.items():
            if v in imports:
                parser.exports[k] = imports[v]

        # Sort the parsed component instructions by the priority defined in the production
        # definition map so that components are added to the model in a way that they correctly
        # resolve references to other components/ports/nodes.
        sorted_component_instructions = sorted(
            parser.components,
            key=self._order_func(KatSpec.COMPONENT_SPECS),
            reverse=True,
        )

        for component_instruction in sorted_component_instructions:
            spec = KatSpec.COMPONENT_SPECS[component_instruction.type]

            if self.prefix is not None:
                name = self.prefix + "_" + component_instruction.name
            else:
                name = component_instruction.name

            args = component_instruction.args[0] or []
            kwargs = component_instruction.args[1] or {}

            resolve_ports(model, args, kwargs)

            try:
                spec.create_model_component(model, name, *args, **kwargs)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, component_instruction, self.text
                ) from e

        sorted_command_instructions = sorted(
            parser.commands, key=self._order_func(KatSpec.COMMAND_SPECS), reverse=True
        )

        for command_instruction in sorted_command_instructions:
            spec = KatSpec.COMMAND_SPECS[command_instruction.type]

            args = command_instruction.args
            # Commands don't support key_value_list so there are no kwargs.
            kwargs = {}

            resolve_ports(model, args, kwargs)

            try:
                spec.set_model_property(model, *args, **kwargs)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, command_instruction, self.text
                ) from e

        # Now that we've added the elements, resolve their references.
        for comp in model.elements.values():
            for param in comp._params:
                param.resolve(imports)

        if len(parser.actions) > 1:
            raise KatParserError(
                "Multiple action instructions were found. Please combine multiple actions using "
                "'serial' or 'parallel'."
            )

        def _recursively_build_action(action_instruction):
            spec = KatSpec.ACTION_SPECS[action_instruction.type]
            args = list(action_instruction.args[0] or [])
            kwargs = action_instruction.args[1] or {}
            resolve_parameters(model, args, kwargs)

            for i, arg in enumerate(args):
                if isinstance(arg, Instruction):
                    # This is a nested action.
                    args[i] = _recursively_build_action(arg)

            try:
                action = spec.action_type(*args, **kwargs)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, action_instruction, self.text
                ) from e

            return action

        if parser.actions:
            action_instruction = parser.actions.pop()

            try:
                root_action = _recursively_build_action(action_instruction)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, action_instruction, self.text
                ) from e
        else:
            root_action_spec = KatSpec.ACTION_SPECS["noxaxis"]
            LOGGER.info(
                f"Assuming default action '{root_action_spec.instruction}' because no action was "
                f"specified."
            )
            root_action = root_action_spec.action_type()

        model.analysis = root_action

        return model

    def _order_func(self, specs):
        """Create an order function that returns the priority of a given instruction.

        The lambda function returned here takes as input a :class:`.Instruction`.
        """
        return lambda instruction: specs[instruction.type].priority


class _KatLEX(Lexer):
    """Kat lexer, default state."""

    # Tokens and their canonical textual equivalents, where appropriate. The values here are used
    # by the generator to map tokens to text.
    TOKEN_MAP = {
        "ACTION": None,
        "COMMAND": None,
        "COMPONENT": None,
        "EXPORT": None,
        "OBJECT": None,
    }

    tokens = set(TOKEN_MAP)

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    def __init__(self):
        self.errors = []
        self.nesting = []

    @_(r"\n+")
    def ignore_newline(self, t):
        self.lineno += t.value.count("\n")

    @_(r"[a-zA-Z_][a-zA-Z0-9_]*\s*=\s*\(?")
    def OBJECT(self, t):
        if "(" in t.value:
            self.push_state(_KatModuleLEX)
        else:
            self.push_state(_KatInstructionLEX)
        self.index -= len(t.value)
        t.value = t.value.split("=")[0].strip()
        self.index += len(t.value)
        return t

    # All command, component and action names, sorted descending by length so the parser matches in
    # a greedy way.
    # These tokens must be specified together here so that longer instructions don't mismatch to
    # shorter ones of a different type, e.g. the command "modes" and the component "mod".
    # See https://sly.readthedocs.io/en/latest/sly.html#specification-of-token-match-patterns,
    # where it says "Longer tokens always need to be specified before short tokens."
    @_(*KatSpec.ALL_NAMES)
    def COMMAND_COMPONENT_ACTION(self, t):
        self.push_state(_KatInstructionLEX)
        # Identify which type of token this is.
        if t.value in KatSpec.COMMAND_NAMES:
            t.type = "COMMAND"
        elif t.value in KatSpec.COMPONENT_NAMES:
            t.type = "COMPONENT"
        elif t.value in KatSpec.ACTION_NAMES:
            t.type = "ACTION"
        return t

    @_("export")
    def EXPORT(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (f"Command '{command}' unrecognised", self.lineno, self.index)
        )
        self.index += len(command)
        return t


class _KatModuleLEX(Lexer):
    # Tokens and their canonical textual equivalents, where appropriate. The values here are used
    # by the generator to map tokens to text.
    TOKEN_MAP = {
        "TEXT": r"\(",
        "END": "\n",
    }

    tokens = set(TOKEN_MAP)

    literals = {"="}

    ignore = " \t"

    @_(TOKEN_MAP["TEXT"])
    def TEXT(self, t):
        nesting_level = 1
        t.value = ""
        while nesting_level > 0:
            c = self.text[self.index]
            if c == "(":
                nesting_level += 1
            elif c == ")":
                nesting_level -= 1
            elif c == r"\n":
                self.lineno += 1
            t.value += c
            self.index += 1
        t.value = t.value[:-1]
        return t

    @_(TOKEN_MAP["END"])
    def END(self, t):
        self.lineno += t.value.count("\n")
        self.pop_state()
        return t


class _KatInstructionLEX(Lexer):
    # Tokens and their literal textual equivalents, where appropriate. The values here are used
    # by the generator to map tokens to text.
    TOKEN_MAP = {
        "ACTION": None,  # This is defined here again. See the comment on the ACTION method below.
        "PLUS": r"\+",
        "MINUS": r"-",
        "TIMES": r"\*",
        "POWER": r"\*\*",
        "DIVIDE": r"/",
        "COMMA": r",",
        "FUNCTION_NAME": None,
        "PARAMETER": None,
        "NUMBER": None,
        "STRING": None,
        "LPAREN": r"\(",
        "RPAREN": r"\)",
        "LBRACKET": r"\[",
        "RBRACKET": r"\]",
        "END": "\n",
    }

    tokens = set(TOKEN_MAP)

    literals = {"="}

    FUNCTION_NAME = "cos|sin"
    PARAMETER = "&[a-zA-Z_][a-zA-Z0-9_.]*"
    POWER = TOKEN_MAP["POWER"]
    PLUS = TOKEN_MAP["PLUS"]
    MINUS = TOKEN_MAP["MINUS"]
    TIMES = TOKEN_MAP["TIMES"]
    DIVIDE = TOKEN_MAP["DIVIDE"]
    COMMA = TOKEN_MAP["COMMA"]

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    # Redefine the ACTION token from _KatLEX. This is necessary because SLY (apparently) doesn't
    # support inclusive states when pushing a new lexing state onto the stack, and we need to be
    # able to parse nested actions. This method's code is also different to _KatLEX.ACTION because
    # we don't want to again push a new state onto the stack like we do in _KatLEX.
    @_(*KatSpec.ACTION_NAMES)
    def ACTION(self, t):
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

    @_(r"[a-zA-Z_][a-zA-Z0-9_.]*\*?", "inf")
    def STRING(self, t):
        if t.value == "inf":
            t.type = "NUMBER"
            return self.NUMBER(t)
        return t

    @_(TOKEN_MAP["END"])
    def END(self, t):
        self.lineno += t.value.count("\n")
        if len(self.nesting) == 0:
            self.pop_state()
            return t

    @_(TOKEN_MAP["LPAREN"])
    def LPAREN(self, t):
        self.nesting.append(("(", self.lineno))
        self.push_state(_KatInstructionLEX)
        return t

    @_(TOKEN_MAP["RPAREN"])
    def RPAREN(self, t):
        try:
            assert self.nesting.pop()[0] == "("
            self.pop_state()
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ')'", self.lineno, self.index))
        return t

    @_(TOKEN_MAP["LBRACKET"])
    def LBRACKET(self, t):
        self.nesting.append(("[", self.lineno))
        return t

    @_(TOKEN_MAP["RBRACKET"])
    def RBRACKET(self, t):
        try:
            self.nesting.pop()
        except IndexError:
            self.errors.append((f"Extraneous ']'", self.lineno, self.index))
        return t


class _KatYACC(Parser):
    # Silence shift/reduce conflict warning
    log = logging.getLogger()
    log.setLevel(logging.ERROR)

    # Note: TOKEN_MAP and LITERALS are not part of SLY. These are used by :class:`.KatGenerator`.
    TOKEN_MAP = {
        **_KatLEX.TOKEN_MAP,
        **_KatInstructionLEX.TOKEN_MAP,
        **_KatModuleLEX.TOKEN_MAP,
    }
    LITERALS = set(
        (*_KatLEX.literals, *_KatInstructionLEX.literals, *_KatModuleLEX.literals)
    )

    tokens = set(TOKEN_MAP)

    precedence = (
        ("left", "RPAREN"),
        ("left", "PLUS", "MINUS"),
        ("left", "TIMES", "DIVIDE"),
        ("left", "POWER"),
        ("right", "UMINUS"),
    )

    _operators = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.truediv,
        "**": operator.pow,
    }

    _functions = {
        "cos": np.cos,
        "sin": np.sin,
    }

    def __init__(self, prefix):
        self.prefix = prefix
        self.components = []
        self.commands = []
        self.actions = []
        self.exports = {}
        self.kittens = {}
        self.errors = []

    @_("instruction END", "statement instruction END")
    def statement(self, p):
        pass

    @_("expr", "STRING", "tags", "exprs")
    def value(self, p):
        return p[0]

    @_(
        "expr PLUS expr",
        "expr MINUS expr",
        "expr TIMES expr",
        "expr DIVIDE expr",
        "expr POWER expr",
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

    @_("LPAREN expr RPAREN")
    def expr(self, p):
        return p[1]

    @_("NUMBER", "function")
    def expr(self, p):
        return p[0]

    @_("")
    def empty(self, p):
        pass

    @_("PARAMETER")
    def expr(self, p):
        string = p[0]
        if self.prefix is not None:
            c = string[0]
            string = string.lstrip("&")
            string = c + self.prefix + "_" + string

        def fn(model, mapping, string):
            param = string.lstrip("&")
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

        return lambda model, mapping: fn(model, mapping, string)

    @_("FUNCTION_NAME LPAREN expr RPAREN")
    def function(self, p):
        expr = p.expr
        fn = self._functions[p[0]]
        if not callable(expr):
            return fn(expr)
        return lambda model, mapping: fn(expr(model, mapping))

    @_("value", "value_list value")
    def value_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[1])
        return p[0]

    @_("STRING '=' value")
    def key_value_pair(self, p):
        return {p.STRING: p.value}

    @_("key_value_pair", "key_value_list key_value_pair")
    def key_value_list(self, p):
        if len(p) == 1:
            return p[0]
        p[0].update(p[1])
        return p[0]

    @_("value_list", "value_list key_value_list", "key_value_list", "empty")
    def params(self, p):
        try:
            vlist = p.value_list
        except KeyError:
            vlist = None
        try:
            kvlist = p.key_value_list
        except KeyError:
            kvlist = None
        return (vlist, kvlist)

    @_("expr", "exprs", "expr_list COMMA expr", "expr_list COMMA exprs")
    def expr_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[2])
        return p[0]

    @_("LBRACKET expr_list RBRACKET")
    def exprs(self, p):
        return p.expr_list

    @_("STRING", "tag_list STRING")
    def tag_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[1])
        return p[0]

    @_("LBRACKET tag_list RBRACKET")
    def tags(self, p):
        return p.tag_list

    @_("action", "action_list action")
    def action_list(self, p):
        if len(p) == 1:
            return [p[0]]
        p[0].append(p[1])
        return p[0]

    @_("ACTION params", "ACTION LPAREN params RPAREN")
    def action(self, p):
        return Instruction(p.ACTION, None, p.params, p.lineno)

    @_("ACTION LPAREN action_list params RPAREN")
    def action(self, p):
        # Append the action list to the positional args.
        args, kwargs = p.params
        if args is None:
            args = []
        args = (*p.action_list, *args)
        return Instruction(p.ACTION, None, (args, kwargs), p.lineno)

    @_("action")
    def instruction(self, p):
        self.actions.append(p[0])

    @_("COMPONENT STRING params", "COMPONENT STRING LPAREN params RPAREN")
    def instruction(self, p):
        self.components.append(Instruction(p.COMPONENT, p.STRING, p.params, p.lineno))

    @_("COMMAND value_list", "COMMAND LPAREN value_list RPAREN")
    def instruction(self, p):
        self.commands.append(Instruction(p.COMMAND, None, p.value_list, p.lineno))

    @_("EXPORT LPAREN STRING STRING RPAREN")
    def instruction(self, p):
        if "." in p.STRING1:
            self.errors.append(("Illegal '.' in exported name", p.lineno, p.index))
            return
        name = self.prefix + "." + p.STRING1
        param = self.prefix + "_" + p.STRING0
        self.exports[name] = param

    @_("EXPORT LPAREN PARAMETER STRING RPAREN")
    def instruction(self, p):
        if "." in p.STRING:
            self.errors.append(("Illegal '.' in exported name", p.lineno, p.index))
            return
        name = self.prefix + "." + p.STRING
        param = self.prefix + "_" + p.PARAMETER.lstrip("&")
        self.exports[name] = param

    @_("OBJECT '=' STRING")
    def instruction(self, p):
        self.kittens[p.OBJECT] = {"path": p.STRING, "text": None}

    @_("OBJECT '=' TEXT")
    def instruction(self, p):
        self.kittens[p.OBJECT] = {"path": None, "text": p.TEXT}

    def error(self, p):
        if p is None:
            msg = "Unexpected end of file"
            self.errors.append((msg, None, None))
            return
        elif p.type == "ERROR":
            return
        msg = f"Got unexpected token {p.value} of type {p.type}"
        self.errors.append((msg, p.lineno, p.index))
