# flake8: noqa

"""Finesse kat-script parser."""

import logging
import re
import operator
import numpy as np
from collections import namedtuple

from sly import Lexer, Parser

from .. import Model, analysis, components, detectors, gaussian, locks
from ..exceptions import KatParserError

LOGGER = logging.getLogger(__name__)

Instruction = namedtuple("Instruction", ["type", "name", "args", "line"])


def kat_command_wraps(primary, *args):
    """Decorator to define the canonical :class:`~finesse.Model` field names used in the kat \
    script representation of this command.

    If the primary field is None, then the command will not be dumped by the generator. See
    :meth:`KatGenerator.available_command_script_lines` for more information.

    This is used by :class:`~finesse.parse.KatGenerator`, which reads the functions such as
    :func:`maxtem` below to determine which properties of :class:`~finesse.Model` it must read to
    dump the kat script command.
    """

    def wrapper(calling_func):
        calling_func.KAT_COMMAND_WRAPPED_FIELDS = (primary, *args)
        return calling_func

    return wrapper


@kat_command_wraps("maxtem")
def maxtem(model, value):  # __NODOC__
    """Set the model maxtem to the specified value"""
    model.maxtem = value


@kat_command_wraps("lambda0")
def lambda0(model, value):  # __NODOC__
    """Set the default model wavelength and epsilon"""
    model.lambda0 = value
    model.epsilon = value / (2 * np.pi)


@kat_command_wraps("homs")
def modes(model, *args, **kwargs):  # __NODOC__
    """Wrapper around :func:`.Model.select_modes`"""

    def format_mode_list(modes, level=1, maxdepth=2):
        """Recursively format a mode list up to maxdepth levels."""
        if isinstance(modes, list):
            if level > maxdepth:
                raise ValueError(
                    f"Cannot specify mode list with greater than {maxdepth:d} dimensions."
                )

            for i, mode in enumerate(modes):
                modes[i] = format_mode_list(mode, level + 1)

        return modes

    args = list(args)
    # The first argument can be a list of modes, which we have to properly format.
    args[0] = format_mode_list(args[0])

    model.select_modes(*args, **kwargs)


@kat_command_wraps("startnode")
def startnode(model, node):  # __NODOC__
    """Set the starting node for beamtracing"""
    model.startnode = node


class KatParser:
    """Kat file lexer, parser and builder.

    Parameters
    ----------
    prefix : str, optional
        String to prefix each constructed component's name with.
    """

    # Mappings of kat script instructions to Python types.
    # The keys of this outer dict should be the name of the tokens used by the lexer for these
    # instructions.
    PRODUCTIONS = {
        # Component map.
        # These are defined in separate dictionaries, which are constructed in separate passes, as
        # e.g. Spaces need the components they are connected to to already be constructed.
        "COMPONENT": [
            {
                "laser": components.Laser,
                "l": components.Laser,
                "mirror": components.Mirror,
                "m": components.Mirror,
                "beam_splitter": components.Beamsplitter,
                "bs": components.Beamsplitter,
                "directional_beam_splitter": components.DirectionalBeamsplitter,
                "dbs": components.DirectionalBeamsplitter,
                "isolator": components.Isolator,
                "isol": components.Isolator,
                "lens": components.Lens,
                "modulator": components.Modulator,
                "mod": components.Modulator,
                "photodiode": components.Photodiode,
                "signal_generator": components.SignalGenerator,
                "fsig": components.SignalGenerator,
                "variable": components.Variable,
                "var": components.Variable,
            },
            {
                "space": components.Space,
                "s": components.Space,
                "cavity": components.Cavity,
                "cav": components.Cavity,
                "amplitude_detector": detectors.AmplitudeDetector,
                "ad": detectors.AmplitudeDetector,
                "beam_property_detector": detectors.BeamPropertyDetector,
                "bp": detectors.BeamPropertyDetector,
                "cp": detectors.CavityPropertyDetector,
                "ccd": detectors.CCD,
                "ccdline": detectors.CCDScanLine,
                "ccdpx": detectors.CCDPixel,
                "fcam": detectors.FieldCamera,
                "fline": detectors.FieldScanLine,
                "fpx": detectors.FieldPixel,
                "motion_detector": detectors.MotionDetector,
                "xd": detectors.MotionDetector,
                "power_detector": detectors.PowerDetector,
                "pd": detectors.PowerDetector,
                "splitpd": detectors.SplitPD,
                "quantum_noise_detector": detectors.QuantumNoiseDetector,
                "qd": detectors.QuantumNoiseDetector,
                "quantum_shot_noise_detector": None,
                "qshot": None,
                "lock": locks.Lock,
                "gauss": gaussian.Gauss,
            },
        ],
        # Commands that don't construct a component, but perform some other function (and hence
        # don't have a mandatory name parameter). The functions referenced here must use the
        # @kat_command_wraps decorator.
        "COMMAND": {
            "lambda": lambda0,
            "maxtem": maxtem,
            "modes": modes,
            "startnode": startnode,
        },
        # Action instructions.
        "ACTION": {
            # Group actions.
            "serial": analysis.actions.Serial,
            "parallel": analysis.actions.Parallel,
            # Axes.
            "noxaxis": analysis.actions.Noxaxis,
            "xaxis": analysis.actions.Xaxis,
            "x2axis": analysis.actions.X2axis,
            "x3axis": analysis.actions.X3axis,
            # Model physics.
            "abcd": analysis.actions.ABCD,
            "beam_trace": analysis.actions.BeamTrace,
            "utility_trace": analysis.actions.UtilityTrace,
            # Utilities.
            "folder": analysis.actions.Folder,
            "incrementing_folder": analysis.actions.IncrementingFolder,
            "plot": analysis.actions.Plot,
            "print": analysis.actions.Printer,
            "print_model": analysis.actions.PrintModel,
            "print_solution": analysis.actions.PrintSolution,
            "print_attr": analysis.actions.PrintAttr,
            "repr_attr": analysis.actions.ReprAttr,
            "debug": analysis.actions.Debug,
        },
    }

    def __init__(self, prefix=None):
        self.lexer = _KatLEX()
        self.parser = _KatYACC(prefix)
        self.reset()
        self.prefix = prefix

    def reset(self):
        """Delete all parsed code, resetting the parser to a newly constructed state."""
        self.text = ""
        self.parser.reset()
        self.lexer.reset()

    def parse(self, text=None, path=None):
        """Parses a kat file into an intermediate internal representation, which
        can then be built by :meth:`.KatParser.build`. One of either `text` or
        `path` must be provided.

        Parameters
        ----------
        text : str, optional
            String containing the kat code to be parsed.

        path : str, optional
            Path of a file containing the kat code to be parsed.

        Raises
        ------
        ValueError
            If either both or neither of `text` and `path` are specified.

        KatParserError
            If an error occurs during parsing.
        """
        if text is None and path is None:
            raise ValueError("must provide either text or a path")

        if path is not None:
            if text is not None:
                raise ValueError("cannot specify both text and a file to parse")

            with open(path, "r") as obj:
                text = obj.read()

            source = path
        else:
            source = "from user input"

        # As we have no way of detecting EOF and calling pop_state() from
        # within the component lexer, we must ensure that all files end in a
        # newline
        self.text += f"{text}\n"

        tokens = self.lexer.tokenize(self.text)
        self.parser.parse(tokens)
        errors = sorted(self.lexer.errors + self.parser.errors, key=lambda tup: tup[1])
        if len(errors) > 0:
            raise KatParserError.with_lines_and_columns(errors, self.text)

        LOGGER.info("Parsed %s", source)

    def build(self, model=None):
        """Constructs a new model or appends to an existing model using the parsed kat code.

        Parameters
        ----------
        model : :class:`.Model`, optional
            Model object to add components to. If not specified, create
            a new model.

        Returns
        -------
        :class:`~finesse.Model`
            The constructed model.
        """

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

        def clean_exception(e, instruction):
            """Clean up the exception error message raised from the Python API.

            Replaces among other things the "__init__()" part with the name of the command being
            called.
            """

            def sub1(match):
                n = int(match.group())
                return str(n - 1)

            line = self.text.split("\n")[instruction.line - 1]
            msg = e.args[0].replace("__init__()", f"'{instruction.type}'")
            msg = re.sub(r"([a-zA-Z0-9]+)\(\)", r"'\1'", msg)

            if "arguments" in msg:
                msg = re.sub(r"\b[0-9]+\b", sub1, msg)

            if len(e.args) >= 1:
                e.args = (msg,) + e.args[1:]

        model = model or Model()
        imports = {}

        for name, kitten in self.parser.kittens.items():
            if self.prefix is not None:
                prefix = self.prefix + "_" + name
            else:
                prefix = name
            k = KatParser(prefix)
            k.parse(**kitten)
            k.build(model=model)
            imports.update(k.parser.exports)

        for k, v in self.parser.exports.items():
            if v in imports:
                self.parser.exports[k] = imports[v]

        for constructor_pass in self.PRODUCTIONS["COMPONENT"]:
            for component in self.parser.components:
                if component.type not in constructor_pass:
                    continue
                constructor = constructor_pass[component.type]
                if self.prefix is not None:
                    name = self.prefix + "_" + component.name
                else:
                    name = component.name
                args = component.args[0] or []
                kwargs = component.args[1] or {}

                resolve_ports(model, args, kwargs)
                try:
                    c = constructor(name, *args, **kwargs)
                    model.add(c)
                except Exception as e:
                    clean_exception(e, component)
                    # Raise exception with bad line but no explicit column.
                    raise KatParserError.with_lines_and_columns(
                        ((e, component.line, None),), self.text,
                    ) from e

        for command in self.parser.commands:
            fn = self.PRODUCTIONS["COMMAND"][command.type]
            args = command.args
            # Commands don't support key_value_list so there are no kwargs.
            kwargs = {}

            resolve_ports(model, args, kwargs)
            try:
                fn(model, *args, **kwargs)
            except Exception as e:
                # Raise exception with bad line but no explicit column.
                clean_exception(e, command)
                raise KatParserError.with_lines_and_columns(
                    ((e, command.line, None),), self.text,
                ) from e

        if len(self.parser.actions) > 1:
            raise KatParserError(
                "Multiple action instructions were found. Please combine multiple actions using "
                "'serial' or 'parallel'."
            )

        def _recursively_build_action(action_params):
            constructor = self.PRODUCTIONS["ACTION"][action_params.type]
            args = list(action_params.args[0] or [])
            kwargs = action_params.args[1] or {}
            resolve_parameters(model, args, kwargs)

            for i, arg in enumerate(args):
                if isinstance(arg, Instruction):
                    # This is a nested action.
                    args[i] = _recursively_build_action(arg)

            try:
                action = constructor(*args, **kwargs)
            except Exception as e:
                clean_exception(e, action_params)
                # Raise exception with bad line but no explicit column.
                raise KatParserError.with_lines_and_columns(
                    ((e, action_params.line, None),), self.text,
                ) from e

            return action

        if self.parser.actions:
            root_action = _recursively_build_action(self.parser.actions.pop())
        else:
            root_action = analysis.actions.Noxaxis()
            LOGGER.info(
                f"Assuming default action '{root_action}' because no action was specified."
            )

        model.analysis = root_action

        for comp in model.elements.values():
            for param in comp._params:
                param.resolve(imports)

        return model

    @classmethod
    def available_components(cls, sort_length=True, reverse=True):
        names = [
            component for cmps in cls.PRODUCTIONS["COMPONENT"] for component in cmps
        ]
        if sort_length:
            return sorted(names, key=lambda cmp: len(cmp), reverse=reverse)

    @classmethod
    def available_commands(cls, sort_length=True, reverse=True):
        names = [command for command in cls.PRODUCTIONS["COMMAND"]]
        if sort_length:
            return sorted(names, key=lambda cmp: len(cmp), reverse=reverse)

    @classmethod
    def available_actions(cls, sort_length=True, reverse=True):
        names = [action for action in cls.PRODUCTIONS["ACTION"]]
        if sort_length:
            return sorted(names, key=lambda cmp: len(cmp), reverse=reverse)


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
        self.reset()

    def reset(self):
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

    # Sort descending by length so the parser matches in a greedy way.
    @_(*KatParser.available_actions(sort_length=True, reverse=True))
    def ACTION(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    # Sort descending by length so the parser matches in a greedy way.
    @_(*KatParser.available_commands(sort_length=True, reverse=True))
    def COMMAND(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    # Sort descending by length so the parser matches in a greedy way.
    @_(*KatParser.available_components(sort_length=True, reverse=True))
    def COMPONENT(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    @_("export")
    def EXPORT(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    def error(self, t):
        command = t.value.split("\n")[0].split(" ")[0]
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
            elif c == self.TOKEN_MAP["END"]:
                self.lineno += 1
            t.value += c
            self.index += 1
        t.value = t.value[:-1]
        return t

    @_(TOKEN_MAP["END"])
    def END(self, t):
        self.lineno += t.value.count(self.TOKEN_MAP["END"])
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
    @_(*KatParser.available_actions(sort_length=True, reverse=True))
    def ACTION(self, t):
        return t

    # Number token including scientific notation, float,
    # or +/- inf (all states).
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
        self.lineno += t.value.count(self.TOKEN_MAP["END"])
        if len(self.nesting) == 0:
            self.pop_state()
            return t

    @_(TOKEN_MAP["LPAREN"])
    def LPAREN(self, t):
        self.nesting.append((self.TOKEN_MAP["LPAREN"], self.lineno))
        self.push_state(_KatInstructionLEX)
        return t

    @_(TOKEN_MAP["RPAREN"])
    def RPAREN(self, t):
        try:
            assert self.nesting.pop()[0] == self.TOKEN_MAP["LPAREN"]
            self.pop_state()
        except (IndexError, AssertionError):
            self.errors.append(
                (f"Extraneous '{self.TOKEN_MAP['RPAREN']}'", self.lineno, self.index)
            )
        return t

    @_(TOKEN_MAP["LBRACKET"])
    def LBRACKET(self, t):
        self.nesting.append((self.TOKEN_MAP["LBRACKET"], self.lineno))
        return t

    @_(TOKEN_MAP["RBRACKET"])
    def RBRACKET(self, t):
        try:
            self.nesting.pop()
        except IndexError:
            self.errors.append(
                (f"Extraneous '{self.TOKEN_MAP['RBRACKET']}'", self.lineno, self.index)
            )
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

    def __init__(self, prefix):
        self.reset()
        self.prefix = prefix

    def reset(self):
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
