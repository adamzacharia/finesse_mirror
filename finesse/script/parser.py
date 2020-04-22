# flake8: noqa

"""Finesse kat-script parser."""

import logging
import re
import operator
from collections import namedtuple
from copy import deepcopy

import numpy as np
from sly import Lexer, Parser

from .. import Model, analysis, components, detectors, gaussian, locks
from ..exceptions import KatParserError
from .base import BaseKatParser

LOGGER = logging.getLogger(__name__)


class ProdSpec:
    """Production specification, used to define a kat script instruction and how it maps to a \
    Python type.
    """

    def __init__(self, ptype, aliases=None, priority=0):
        if aliases is None:
            aliases = []
        aliases = tuple(aliases)

        self.ptype = ptype
        self.aliases = aliases
        self.priority = priority


# Instructions parsed from kat script: the token type, name, argument list and line it starts on.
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


def add_instruction_specs(cls):
    """Build instruction specification dicts and add to class fields.

    This is a decorator so that it can run after the _token_specs() classmethod is created.
    """
    # Production lists with aliases separated into their own fields.
    cls._COMMAND_SPECS = cls._token_specs("COMMAND")
    cls._COMPONENT_SPECS = cls._token_specs("COMPONENT")
    cls._ACTION_SPECS = cls._token_specs("ACTION")

    # Available instruction names, sorted in descending order of length (for matching in the
    # parser).
    cls._COMMAND_NAMES = sorted(
        cls._COMMAND_SPECS.keys(), key=lambda cmd: len(cmd), reverse=True
    )
    cls._COMPONENT_NAMES = sorted(
        cls._COMPONENT_SPECS.keys(), key=lambda cmd: len(cmd), reverse=True
    )
    cls._ACTION_NAMES = sorted(
        cls._ACTION_SPECS.keys(), key=lambda cmd: len(cmd), reverse=True
    )

    return cls


@add_instruction_specs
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

    # Mappings of kat script instructions to Python types.
    # The keys of this outer dict should be the name of the tokens used by the lexer for these
    # instructions.
    PRODUCTIONS = {
        # Component map.
        # The priority setting is used to define the order in which components are built into the
        # Python model by the parser. This is imporant for e.g. cavities, which rely on other
        # components being defined first.
        # Higher priorities are parsed first.
        "COMPONENT": {
            # Components.
            "beam_splitter": ProdSpec(
                components.Beamsplitter, aliases=["bs"], priority=10
            ),
            "cavity": ProdSpec(components.Cavity, aliases=["cav"], priority=5),
            "directional_beam_splitter": ProdSpec(
                components.DirectionalBeamsplitter, aliases=["dbs"], priority=10
            ),
            "isolator": ProdSpec(components.Isolator, aliases=["isol"], priority=10),
            "laser": ProdSpec(components.Laser, aliases=["l"], priority=10),
            "lens": ProdSpec(components.Lens, priority=10),
            "mirror": ProdSpec(components.Mirror, aliases=["m"], priority=10),
            "modulator": ProdSpec(components.Modulator, aliases=["mod"], priority=10),
            "photodiode": ProdSpec(components.Photodiode, priority=10),
            "signal_generator": ProdSpec(
                components.SignalGenerator, aliases=["fsig"], priority=10
            ),
            "space": ProdSpec(components.Space, aliases=["s"], priority=5),
            "variable": ProdSpec(components.Variable, aliases=["var"], priority=10),
            # Detectors.
            "amplitude_detector": ProdSpec(
                detectors.AmplitudeDetector, aliases=["ad"], priority=5
            ),
            "beam_property_detector": ProdSpec(
                detectors.BeamPropertyDetector, aliases=["bp"], priority=5
            ),
            "ccd": ProdSpec(detectors.CCD, priority=5),
            "ccdline": ProdSpec(detectors.CCDScanLine, priority=5),
            "ccdpx": ProdSpec(detectors.CCDPixel, priority=5),
            "cp": ProdSpec(detectors.CavityPropertyDetector, priority=5),
            "fcam": ProdSpec(detectors.FieldCamera, priority=5),
            "fline": ProdSpec(detectors.FieldScanLine, priority=5),
            "fpx": ProdSpec(detectors.FieldPixel, priority=5),
            "motion_detector": ProdSpec(
                detectors.MotionDetector, aliases=["xd"], priority=5
            ),
            "power_detector": ProdSpec(
                detectors.PowerDetector, aliases=["pd"], priority=5
            ),
            "quantum_noise_detector": ProdSpec(
                detectors.QuantumNoiseDetector, aliases=["qd"], priority=5
            ),
            "quantum_shot_noise_detector": ProdSpec(
                None, aliases=["qshot"], priority=5
            ),
            "splitpd": ProdSpec(detectors.SplitPD, priority=5),
            # Lock.
            "lock": ProdSpec(locks.Lock, priority=5),
            # Gauss.
            "gauss": ProdSpec(gaussian.Gauss, priority=5),
        },
        # Commands that don't construct a component, but perform some other function (and hence
        # don't have a mandatory name parameter). The functions referenced here must use the
        # @kat_command_wraps decorator.
        "COMMAND": {
            "lambda": ProdSpec(lambda0),
            "maxtem": ProdSpec(maxtem),
            "modes": ProdSpec(modes),
            "startnode": ProdSpec(startnode),
        },
        # Action instructions.
        "ACTION": {
            # Group actions.
            "parallel": ProdSpec(analysis.actions.Parallel),
            "serial": ProdSpec(analysis.actions.Serial),
            # Axes.
            "noxaxis": ProdSpec(analysis.actions.Noxaxis),
            "xaxis": ProdSpec(analysis.actions.Xaxis),
            "x2axis": ProdSpec(analysis.actions.X2axis),
            "x3axis": ProdSpec(analysis.actions.X3axis),
            # Model physics.
            "abcd": ProdSpec(analysis.actions.ABCD),
            "beam_trace": ProdSpec(analysis.actions.BeamTrace),
            "utility_trace": ProdSpec(analysis.actions.UtilityTrace),
            # Utilities.
            "debug": ProdSpec(analysis.actions.Debug),
            "folder": ProdSpec(analysis.actions.Folder),
            "incrementing_folder": ProdSpec(analysis.actions.IncrementingFolder),
            "plot": ProdSpec(analysis.actions.Plot),
            "print": ProdSpec(analysis.actions.Printer),
            "print_model": ProdSpec(analysis.actions.PrintModel),
            "print_solution": ProdSpec(analysis.actions.PrintSolution),
            "print_attr": ProdSpec(analysis.actions.PrintAttr),
            "repr_attr": ProdSpec(analysis.actions.ReprAttr),
        },
    }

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
            parser.components, key=self._order_func(self._COMPONENT_SPECS), reverse=True
        )

        for component_instruction in sorted_component_instructions:
            spec = self._COMPONENT_SPECS[component_instruction.type]
            if self.prefix is not None:
                name = self.prefix + "_" + component_instruction.name
            else:
                name = component_instruction.name
            args = component_instruction.args[0] or []
            kwargs = component_instruction.args[1] or {}

            resolve_ports(model, args, kwargs)
            try:
                c = spec.ptype(name, *args, **kwargs)
                model.add(c)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, component_instruction, self.text
                ) from e

        sorted_command_instructions = sorted(
            parser.commands, key=self._order_func(self._COMMAND_SPECS), reverse=True
        )

        for command_instruction in sorted_command_instructions:
            spec = self._COMMAND_SPECS[command_instruction.type]
            args = command_instruction.args
            # Commands don't support key_value_list so there are no kwargs.
            kwargs = {}

            resolve_ports(model, args, kwargs)
            try:
                spec.ptype(model, *args, **kwargs)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, command_instruction, self.text
                ) from e

        if len(parser.actions) > 1:
            raise KatParserError(
                "Multiple action instructions were found. Please combine multiple actions using "
                "'serial' or 'parallel'."
            )

        def _recursively_build_action(action_instruction):
            spec = self._ACTION_SPECS[action_instruction.type]
            args = list(action_instruction.args[0] or [])
            kwargs = action_instruction.args[1] or {}
            resolve_parameters(model, args, kwargs)

            for i, arg in enumerate(args):
                if isinstance(arg, Instruction):
                    # This is a nested action.
                    args[i] = _recursively_build_action(arg)

            try:
                action = spec.ptype(*args, **kwargs)
            except Exception as e:
                # Raise exception with bad line.
                raise KatParserError.with_parsed_instruction(
                    e, action_instruction, self.text
                ) from e

            return action

        if parser.actions:
            root_action = _recursively_build_action(parser.actions.pop())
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
    def _token_specs(cls, token):
        LOGGER.debug(f"Building component production specification map for {token}.")

        specs = {}

        for name, spec in cls.PRODUCTIONS[token].items():
            specs[name] = spec

            for alias in spec.aliases:
                # Copy spec and remove aliases.
                alias_spec = deepcopy(spec)
                alias_spec.aliases = []
                specs[alias] = alias_spec

        return specs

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

    # Names are sorted descending by length so the parser matches in a greedy way.
    @_(*KatParser._COMMAND_NAMES)
    def COMMAND(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    # Names are sorted descending by length so the parser matches in a greedy way.
    @_(*KatParser._ACTION_NAMES)
    def ACTION(self, t):
        self.push_state(_KatInstructionLEX)
        return t

    # Names are sorted descending by length so the parser matches in a greedy way.
    @_(*KatParser._COMPONENT_NAMES)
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
    @_(*KatParser._ACTION_NAMES)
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
