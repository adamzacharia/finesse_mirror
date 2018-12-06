"""
Contains the :class:`.KatParser` class, which is used for
constructing a :class:`.Model` from kat code.
"""

import abc
import logging
import re
from ply import lex, yacc
from collections import OrderedDict
import finesse.components as components
import finesse.detectors as detectors
from finesse.model import Model

LOGGER = logging.getLogger(__name__)


class KatParser(metaclass=abc.ABCMeta):
    """Kat file parser."""

    # Additional states.
    # Note: avoid underscores in state names.
    states = (
        # Component state, required so that component names can be the same as
        # types, e.g. "m1". In this case, STRING token matching is overridden.
        ("component", "inclusive"),
    )

    # Command type tokens.
    reserved = {
        r"l": "LASER",
        r"s": "SPACE",
        r"m[1-2]?": "MIRROR",
        r"bs[1-2]?": "BEAM_SPLITTER",
        r"dbs": "DIRECTIONAL_BEAM_SPLITTER",
        r"mod": "MODULATOR",
        r"lens": "LENS",
        r"ad": "AMPLITUDE_DETECTOR",
        r"pd[0-9]*": "PHOTO_DETECTOR",
        r"cav": "CAVITY",
        r"const": "CONSTANT",
        r"attr": "ATTRIBUTE",
        r"set": "VARIABLE",
        r"func": "FUNCTION",
        r"lock\*?": "LOCK",
        r"put\*?": "PUT",
        r"noplot": "NOPLOT",
        r"FTblock": "FTBLOCK_START",
        r"FTend": "FTBLOCK_END"
    }

    # Top level tokens.
    tokens = [
        "STRING",  # strings in component definitions
        "NUMBER",  # numbers in component definitions
        "FUNCTIONSTRING",  # string for user-defined functions
        "FTBLOCK",
        "NEWLINE",
        "EOF"
    ]

    # Add component type tokens.
    tokens += set(reserved.values())  # use set to get unique values

    # Ignore spaces and tabs.
    t_ignore = ' \t'

    # Ignore comments.
    t_ignore_COMMENT = r'\#.*'

    # FTblock starting comment
    t_ANY_FTBLOCK = r'%%%'

    # All allowed characters after an equals sign
    t_ANY_FUNCTIONSTRING = r"=[^=\n]+"

    def __init__(self):
        """Constructs a new KatParser"""
        self._previous_newline_position = None
        # Lexer and parser.
        self.lexer = lex.lex(module=self, errorlog=LOGGER)
        self.parser = yacc.yacc(module=self, errorlog=LOGGER)
        # Flag for when end of file has been reached.
        self.reset()

    def _default_components(self):
        return {
                # Default simulation components.
                "lasers": [],
                "spaces": [],
                "mirrors": [],
                "beam_splitters": [],
                "directional_beam_splitters": [],
                "modulators": [],
                "lenses": [],
                "amplitude_detectors": [],
                "photo_detectors": [],
                "cavities": [],
                # Non-component commands
                "constants": {},
                "attributes": {},
                "variables": {},
                "functions": {},
                "locks": [],
                "puts": [],
                "noplots": [],
                }

    def parse(self, text=None, path=None):
        """
        Parses a kat file into an intermediate internal representation, which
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

        # Reset the lexer.
        # TODO:phil: do we want to reset the e.g. lineno here, or treat
        # multiple files as one when calling parse() multiple times?
        self.lexer.lineno = 1
        self.lexer.ftblock = None
        self._previous_newline_position = 0
        self.lexer.begin("INITIAL")  # initial state
        self._eof = False

        self.parser.parse(text, lexer=self.lexer)

    def reset(self):
        """
        Delete all parsed code, resetting the parser to a newly constructed
        state.
        """
        self.blocks = OrderedDict()
        self.blocks[None] = self._default_components()

    def build(self, ignored_blocks=[]):
        """
        Constructs a :class:`.Model` from parsed kat code.

        Parameters
        ----------
        ignored_blocks : list, optional
            A list of names of ``FTBLOCK`` sections in the kat code to leave
            out of the model.

        Returns
        -------
        Model
            The constructed :class:`.Model`
        """
        component_constructors = {
                "lasers": components.Laser,
                "mirrors": components.Mirror,
                "beam_splitters": components.Beamsplitter,
                # "directional_beam_splitters": None,
                "modulators": components.Modulator,
                "lenses": components.Lens
                }
        model = Model()
        node_names = ["node", "node1", "node2", "node3", "node4"]
        nodes = {}
        consts = {}
        blocks = {}
        for k in self.blocks:
            if k not in ignored_blocks:
                blocks[k] = self.blocks[k]

        # First pass, just grab constants
        for block, d in blocks.items():
            for k, v in d["constants"].items():
                consts[k] = v

        # Next construct all normal components, and get node names
        for block, d in blocks.items():
            for name, constructor in component_constructors.items():
                for comp in d[name]:
                    for k, v in comp.items():
                        if v in consts:
                            comp[k] = consts[v]
                    args = []
                    ns = []
                    for k in comp:
                        if k in node_names:
                            ns.append(comp[k])
                        else:
                            args.append(comp[k])
                    model.add(constructor(*args))
                    for n in ns:
                        if n in nodes and n != "dump":
                            # TODO:phil: switch to logging module once done
                            print(f"Error in block '{block}': {args[0]}: "
                                  f"Node '{n}' already assigned to"
                                  f"'{nodes[n][0]}'.")
                        else:
                            nodes[n] = (args[0], ns.index(n) + 1)

        # Connect all of the components up with spaces
        for block, d in blocks.items():
            for space in d["spaces"]:
                for k, v in space.items():
                    if v in consts:
                        space[k] = consts[v]
                try:
                    comp1 = nodes[space["node1"]]
                    comp2 = nodes[space["node2"]]
                except KeyError:
                    # TODO:phil: switch to logging module once done
                    print(f"Warning: ignoring unconnected space {space['name']}")
                    continue
                node1 = getattr(getattr(model, comp1[0]), f"n{comp1[1]}")
                node2 = getattr(getattr(model, comp2[0]), f"n{comp2[1]}")
                args = []
                for k in space:
                    if k not in node_names:
                        args.append(space[k])

                model.connect(node1, node2, *args)

        # Apply attributes
        for block, d in blocks.items():
            for k, v in d["attributes"].items():
                component = getattr(model, k)
                for attr, val in v:
                    setattr(component, attr, val)

        # Create cavities
        for block, d in blocks.items():
            for cav in d["cavities"]:
                try:
                    comp1 = nodes[cav["node1"]]
                except KeyError:
                    raise KeyError(f"Node '{cav['node11']}' not in model.")
                try:
                    comp2 = nodes[cav["node2"]]
                except KeyError:
                    raise KeyError(f"Node '{cav['node2']}' not in model.")
                node1 = getattr(getattr(model, comp1[0]), f"n{comp1[1]}")
                node2 = getattr(getattr(model, comp2[0]), f"n{comp2[1]}")
                if (comp1[0] != comp2[0]):
                    model.add(components.Cavity(cav["name"],
                                                node1.o, node1.i, node2.i))
                else:
                    model.add(components.Cavity(cav["name"], node1.o, node2.i))

        return model

    # Token error handling.
    def t_error(self, t):
        # Anything that gets past the other filters.
        pos = t.lexer.lexpos - self._previous_newline_position

        raise KatParserError(f"illegal character '{t.value[0]}'",
                             self.lexer.lineno, pos)

    # Detect new lines (initial state).
    def t_INITIAL_newline(self, t):
        r'\n+'
        self.lexer.lineno += len(t.value)
        self._previous_newline_position = t.lexer.lexpos
        # Generate newline token.
        t.type = "NEWLINE"
        return t

    # Detect new lines (component state).
    # This is identical to t_INITIAL_newline,
    # except it also pops out of the component state.
    def t_component_newline(self, t):
        r'\n+'
        # Pop out of component state.
        t.lexer.pop_state()
        return self.t_INITIAL_newline(t)

    # Detect end of file (initial state).
    def t_INITIAL_eof(self, t):
        if self._eof:
            # EOF token already thrown, so finish.
            return None
        if t.lexer.ftblock is not None:
            # TODO:phil: throw a warning that there's an unterminated FTblock
            pass
        self._eof = True
        # EOF acts like a newline.
        self.lexer.lineno += 1
        # Throw one more EOF token.
        t.type = "EOF"
        return t

    # Detect end of file (component state).
    # This is identical to t_INITIAL_eof,
    # except it also pops out of the component state.
    def t_component_eof(self, t):
        # Pop out of component state.
        t.lexer.pop_state()
        return self.t_INITIAL_eof(t)

    # Component types (initial state).
    def t_INITIAL_STRING(self, t):
        r'[a-zA-Z_][a-zA-Z0-9_]*\**'
        for k, v in self.reserved.items():
            if re.match(k, t.value.lower()):
                t.type = v
        # Begin component parameter parsing state.
        t.lexer.push_state("component")
        return t

    # Component strings, i.e. any word that doesn't begin with a number
    # (component state).
    def t_component_STRING(self, t):
        r'[a-zA-Z_][a-zA-Z0-9_]*\*?'
        if (t.value == "inf"):
            t.type = "NUMBER"
            t.value = float(t.value)
        else:
            t.type = "STRING"
        return t

    # Number token including scientific notation, float,
    # or +/- inf (all states). Alternatively, any string starting with $
    def t_ANY_NUMBER(self, t):
        r'[+-]?((inf|(\d+\.\d*|\d*\.\d+|\d+)([eE]-?\d*\.?\d*)?([pnumkMGT])?)|(\$[a-zA-Z0-9_]+))'
        if (t.value.startswith("$")):
            return t
        if (re.match(".*[pnumkMGT]$", t.value)):
            t.value = t.value.replace("p", "e-12")
            t.value = t.value.replace("n", "e-9")
            t.value = t.value.replace("u", "e-6")
            t.value = t.value.replace("m", "e-3")
            t.value = t.value.replace("k", "e3")
            t.value = t.value.replace("M", "e6")
            t.value = t.value.replace("G", "e9")
            t.value = t.value.replace("T", "e12")
        t.value = float(t.value)
        return t

    def p_error(self, p):
        lineno = self.lexer.lineno

        if p:
            if hasattr(p, 'value'):
                # parser object
                # check for unexpected new line or end of file
                if p.type == "EOF":
                    message = "unexpected end of file"
                    # compensate for mistaken newline
                    lineno -= 1
                elif p.value.startswith("\n"):
                    message = "unexpected end of line"
                    # compensate for mistaken newlines
                    lineno -= p.value.count("\n")
                else:
                    message = str(p)  # "'%s'" % p.value
            else:
                # error message thrown by production
                message = str(p)

                # productions always end with newlines,
                # so errors in productions are on previous lines
                if lineno is not None:
                    lineno -= 1
        else:
            message = "unexpected end of file"

        raise KatParserError(message, line=lineno, pos=self.lexer.lexpos)

    # Top level instruction list.
    # This is the final rule reached in a successful parse.
    def p_instruction_list(self, p):
        '''instruction_list : instruction
                            | instruction_list instruction'''
        pass

    # Empty instruction, e.g. a blank line or the end of the file.
    def p_empty_instruction(self, p):
        '''instruction : end'''
        pass

    # End token, signifying the end of a line and possibly the file.
    def p_end(self, p):
        '''end : NEWLINE
               | EOF'''
        pass

    # List of one or more numbers
    def p_number_list(self, p):
        '''number_list : NUMBER
                       | number_list NUMBER'''
        if len(p) == 3:
            p[0] = p[1]
            p[0].append(p[2])
        else:
            p[0] = [p[1]]

    # List of attribute-value pairs
    def p_attribute_list(self, p):
        '''attribute_list : STRING NUMBER
                          | attribute_list STRING NUMBER'''
        if len(p) == 4:
            p[0] = p[1]
            p[0].append((p[2], p[3]))
        else:
            p[0] = [(p[1], p[2])]

    def p_ftblock(self, p):
        ''' instruction : FTBLOCK STRING STRING end'''
        name = p[3]
        if (p[2] == "FTblock"):
            # TODO:phil: throw warnings if we're either already in an FTblock
            # or if we've already parsed an ftblock with the same name
            p.lexer.ftblock = name
            self.blocks[name] = self._default_components()
        elif (p[2] == "FTend"):
            if (p.lexer.ftblock != name):
                message = (f"Invalid command 'FTend {name}': currently in "
                           f"FTblock '{p.lexer.ftblock}'")
                raise KatParserError(message, line=p.lexer.lineno)
            p.lexer.ftblock = None

    def p_laser(self, p):
        '''instruction : LASER STRING NUMBER NUMBER STRING end
                       | LASER STRING NUMBER NUMBER NUMBER STRING end'''
        params = ["name", "P", "f", "phase", "node"]
        values = p[2:-1]

        if len(values) == 4:
            # Phase not specified.
            values.insert(3, None)

        block = self.lexer.ftblock
        self.blocks[block]["lasers"].append(dict(zip(params, values)))

    def p_space(self, p):
        '''instruction : SPACE STRING NUMBER STRING STRING end
                       | SPACE STRING NUMBER NUMBER STRING STRING end'''
        params = ["name", "L", "n", "node1", "node2"]
        values = p[2:-1]

        if len(values) == 4:
            # Index of refraction not specified.
            # TODO:phil: should we be specifying 1 as the default here, or
            # checking for None in the space constructor later?
            values.insert(2, 1)

        block = self.lexer.ftblock
        self.blocks[block]["spaces"].append(dict(zip(params, values)))

    def p_mirror(self, p):
        '''instruction : MIRROR STRING NUMBER NUMBER NUMBER STRING STRING end'''
        params = ["name", "R", "T", "L", "phi", "node1", "node2"]
        values = p[2:-1]

        if p[1] == "m":
            # R / T
            values.insert(3, None)
        elif p[1] == "m1":
            # T / Loss.
            values.insert(1, None)
        elif p[1] == "m2":
            # R / Loss.
            values.insert(2, None)

        block = self.lexer.ftblock
        self.blocks[block]["mirrors"].append(dict(zip(params, values)))

    def p_beam_splitter(self, p):
        '''instruction : BEAM_SPLITTER STRING NUMBER NUMBER NUMBER NUMBER STRING STRING STRING STRING end'''
        params = ["name", "R", "T", "L", "phi", "alpha", "node1", "node2", "node3", "node4"]
        values = p[2:-1]

        if p[1] == "bs":
            # R / T
            values.insert(3, None)
        elif p[1] == "bs1":
            # T / Loss.
            values.insert(1, None)
        elif p[1] == "bs2":
            # R / Loss.
            values.insert(2, None)

        block = self.lexer.ftblock
        self.blocks[block]["beam_splitters"].append(dict(zip(params, values)))

    def p_directional_beam_splitter(self, p):
        '''instruction : DIRECTIONAL_BEAM_SPLITTER STRING STRING STRING STRING STRING end'''
        params = ["name", "node1", "node2", "node3", "node4"]
        values = p[2:-1]

        block = self.lexer.ftblock
        self.blocks[block]["directional_beam_splitters"].append(dict(zip(params, values)))

    def p_modulator(self, p):
        '''instruction : MODULATOR STRING NUMBER NUMBER NUMBER STRING STRING STRING end
                       | MODULATOR STRING NUMBER NUMBER NUMBER STRING NUMBER STRING STRING end'''
        params = ["name", "f", "midx", "order", "type", "phase", "node1", "node2"]
        values = p[2:-1]

        # TODO:phil: is no phase actually the same as 0 phase?
        if len(values) == 7:
            values.insert(5, 0)

        block = self.lexer.ftblock
        self.blocks[block]["modulators"].append(dict(zip(params, values)))

    def p_lens(self, p):
        '''instruction : LENS STRING NUMBER STRING STRING end'''
        params = ["name", "f", "node1", "node2"]
        values = p[2:-1]

        block = self.lexer.ftblock
        self.blocks[block]["lenses"].append(dict(zip(params, values)))

    def p_amplitude_detector(self, p):
        '''instruction : AMPLITUDE_DETECTOR STRING NUMBER NUMBER NUMBER STRING end
                       | AMPLITUDE_DETECTOR STRING NUMBER STRING end'''
        params = ["name", "n", "m", "f", "node"]
        values = p[2:-1]

        if len(values) == 3:
            # Mode numbers not specified.
            values.insert(1, None)
            values.insert(2, None)

        block = self.lexer.ftblock
        self.blocks[block]["amplitude_detectors"].append(dict(zip(params, values)))

    def p_photo_detector(self, p):
        '''instruction : PHOTO_DETECTOR STRING STRING end
                       | PHOTO_DETECTOR STRING number_list STRING end'''
        # Parameters shared by all photodetectors.
        params = ["name", "node"]
        values = p[2:-1]

        ps = ["f{}", "phase{}"]
        if len(values) == 3:
            for n in range(len(values[1])):
                params.insert(n + 1, ps[n % 2].format(n // 2 + 1))
            values = [values[0], *values[1], values[2]]

        block = self.lexer.ftblock
        self.blocks[block]["photo_detectors"].append(dict(zip(params, values)))

    def p_cavity(self, p):
        '''instruction : CAVITY STRING STRING STRING STRING STRING end'''
        params = ["name", "component1", "node1", "component2", "node2"]
        values = p[2:-1]

        block = self.lexer.ftblock
        self.blocks[block]["cavities"].append(dict(zip(params, values)))

    def p_constant(self, p):
        '''instruction : CONSTANT STRING NUMBER end
                       | CONSTANT STRING STRING end'''
        name = p[2]
        val = p[3]

        block = self.lexer.ftblock
        self.blocks[block]["constants"]["$" + name] = val

    def p_attribute(self, p):
        '''instruction : ATTRIBUTE STRING attribute_list end'''
        comp = p[2]
        attrs = p[3]

        block = self.lexer.ftblock
        if comp in self.blocks[block]["attributes"]:
            self.blocks[block]["attributes"][comp].extend(attrs)
        else:
            self.blocks[block]["attributes"][comp] = attrs

    def p_variable(self, p):
        '''instruction : VARIABLE STRING STRING STRING end'''
        name = p[2]
        parameter = (p[3], p[4])

        block = self.lexer.ftblock
        self.blocks[block]["variables"][name] = parameter

    def p_function(self, p):
        '''instruction : FUNCTION STRING FUNCTIONSTRING end'''
        name = p[2]
        function_string = p[3]

        # Trim the starting "=" from the function string, and any whitespace
        block = self.lexer.ftblock
        self.blocks[block]["functions"][name] = function_string[1:].strip()

    def p_lock(self, p):
        '''instruction : LOCK STRING NUMBER NUMBER NUMBER end'''
        params = ["name", "variable", "gain", "accuracy", "starred"]
        values = p[2:-1]

        if p[1].endswith("*"):
            values.append(True)
        else:
            values.append(False)
        block = self.lexer.ftblock
        self.blocks[block]["locks"].append(dict(zip(params, values)))

    def p_put(self, p):
        '''instruction : PUT STRING STRING NUMBER end'''
        params = ["component", "parameter", "variable", "starred"]
        values = p[2:-1]

        if p[1].endswith("*"):
            values.append(True)
        else:
            values.append(False)
        block = self.lexer.ftblock
        self.blocks[block]["puts"].append(dict(zip(params, values)))

    def p_noplot(self, p):
        '''instruction : NOPLOT STRING end'''
        params = ["output"]
        values = p[2:-1]

        block = self.lexer.ftblock
        self.blocks[block]["noplots"].append(dict(zip(params, values)))


class KatParserError(ValueError):
    """Kat file parser error"""
    def __init__(self, message, line=None, pos=None, **kwargs):
        if line is not None:
            line = int(line)
            if pos is not None:
                pos = int(pos)
                # add line number and position
                message = f"{message} (line {line}, position {pos})"
            else:
                # add line number
                message = f"{message} (line {line})"

        # prepend message
        message = f"syntax error: {message}"

        super().__init__(message, **kwargs)
