"""
Kat file parser.
"""

import abc
import logging
import math
import re
import string
from ply import lex, yacc

LOGGER = logging.getLogger(__name__)



class KatParser(metaclass=abc.ABCMeta):
    """Kat file parser."""

    # Additional states.
    # Note: avoid underscores in state names.
    states = (
        # Component state, required so that component names can be the same as types, e.g. "m1".
        # In this case, STRING token matching is overridden.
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
        r"noplot": "NOPLOT"
    }

    # Top level tokens.
    tokens = [
        "STRING",  # strings in component definitions
        "NUMBER",  # numbers in component definitions
        "FUNCTIONSTRING",  # string for user-defined functions
        "NEWLINE",
        "EOF"
    ]

    # Add component type tokens.
    tokens += set(reserved.values())  # use set to get unique values

    # Ignore spaces and tabs.
    t_ignore = ' \t'

    # Ignore comments.
    # TODO:phil: Treating FTblocks as comments for now
    t_ignore_COMMENT = r'(\#|\%).*'

    # Number token including scientific notation, float, or +/- inf (all states).
    # Alternatively, any string starting with $
    t_ANY_NUMBER = r'[+-]?((inf|(\d+\.\d*|\d*\.\d+|\d+)([eE]-?\d*\.?\d*)?([pnumkMGT])?)|(\$[a-zA-Z0-9_]+))'

    # Any character that isn't an equals sign or newline
    t_ANY_FUNCTIONSTRING = r"=[^=\n]+"

    def __init__(self):
        self._previous_newline_position = None
        # Default simulation components.
        self.lasers = []
        self.spaces = []
        self.mirrors = []
        self.beam_splitters = []
        self.directional_beam_splitters = []
        self.modulators = []
        self.lenses = []
        self.amplitude_detectors = []
        self.photo_detectors = []
        self.cavities = []
        # Non-component commands
        self.constants = {}
        self.attributes = {}
        self.variables = {}
        self.functions = {}
        self.locks = []
        self.puts = []
        self.noplots = []
        # Lexer and parser.
        self.lexer = lex.lex(module=self, errorlog=LOGGER)
        self.parser = yacc.yacc(module=self, errorlog=LOGGER)
        # Flag for when end of file has been reached.
        self._eof = False

    def parse(self, text=None, path=None):
        if text is None and path is None:
            raise ValueError("must provide either text or a path")

        if path is not None:
            if text is not None:
                raise ValueError("cannot specify both text and a file to parse")

            if not os.path.isfile(path):
                raise FileNotFoundError("cannot read '{path}'".format(path=path))

            with open(path, "r") as obj:
                text = obj.read()

        if self._eof:
            # Reset end of file.
            self._eof = False

        # Reset lexer.
        self.lexer.lineno = 1
        self._previous_newline_position = 0
        self.lexer.begin("INITIAL") # initial state

        self.parser.parse(text, lexer=self.lexer)

    # Token error handling.
    def t_error(self, t):
        # Anything that gets past the other filters.
        pos = t.lexer.lexpos - self._previous_newline_position

        raise KatParserError("illegal character '{char}'".format(char=t.value[0]),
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
    # This is identical to t_INITIAL_newline, except it also pops out of the component state.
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
        self._eof = True
        # EOF acts like a newline.
        self.lexer.lineno += 1
        # Throw one more EOF token.
        t.type = "EOF"
        return t

    # Detect end of file (component state).
    # This is identical to t_INITIAL_eof, except it also pops out of the component state.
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

    # Component strings, i.e. any word that doesn't begin with a number (component state).
    def t_component_STRING(self, t):
        r'[a-zA-Z_][a-zA-Z0-9_]*\*?'
        t.type = "STRING"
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
                    message = "'%s'" % p.value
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

    # Top level instruction list. This is the final rule reached in a successful parse.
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

    def p_laser(self, p):
        '''instruction : LASER STRING NUMBER NUMBER STRING end
                       | LASER STRING NUMBER NUMBER NUMBER STRING end'''
        params = ["name", "P", "f", "phase", "node"]
        values = p[2:-1]

        if len(values) == 4:
            # Phase not specified.
            values.insert(3, None)

        self.lasers.append(dict(zip(params, values)))

    def p_space(self, p):
        '''instruction : SPACE STRING NUMBER STRING STRING end
                       | SPACE STRING NUMBER NUMBER STRING STRING end'''
        params = ["name", "L", "n", "node1", "node2"]
        values = p[2:-1]

        if len(values) == 4:
            # Index of refraction not specified.
            values.insert(2, None)

        self.spaces.append(dict(zip(params, values)))

    def p_mirror(self, p):
        '''instruction : MIRROR STRING NUMBER NUMBER NUMBER STRING STRING end'''
        params = ["name", "R", "T", "phi", "node1", "node2"]
        values = p[2:-1]

        if p[1] == "m1":
            # T / Loss.
            params[1] = "T"
            params[2] = "Loss"
        elif p[1] == "m2":
            # R / Loss.
            params[1] = "R"
            params[2] = "Loss"

        self.mirrors.append(dict(zip(params, values)))

    def p_beam_splitter(self, p):
        '''instruction : BEAM_SPLITTER STRING NUMBER NUMBER NUMBER NUMBER STRING STRING STRING STRING end'''
        params = ["name", "R", "T", "phi", "alpha", "node1", "node2", "node3", "node4"]
        values = p[2:-1]

        if p[1] == "bs1":
            # T / Loss.
            params[1] = "T"
            params[2] = "Loss"
        elif p[1] == "bs2":
            # R / Loss.
            params[1] = "R"
            params[2] = "Loss"

        self.beam_splitters.append(dict(zip(params, values)))

    def p_directional_beam_splitter(self, p):
        '''instruction : DIRECTIONAL_BEAM_SPLITTER STRING STRING STRING STRING STRING end'''
        params = ["name", "node1", "node2", "node3", "node4"]
        values = p[2:-1]

        self.directional_beam_splitters.append(dict(zip(params, values)))

    def p_modulator(self, p):
        '''instruction : MODULATOR STRING NUMBER NUMBER NUMBER STRING STRING STRING end
                       | MODULATOR STRING NUMBER NUMBER NUMBER STRING NUMBER STRING STRING end'''
        params = ["name", "f", "midx", "order", "type", "phase", "node1", "node2"]
        values = p[2:-1]

        if len(values) == 7:
            values.insert(5, None)

        self.modulators.append(dict(zip(params, values)))

    def p_lens(self, p):
        '''instruction : LENS STRING NUMBER STRING STRING end'''
        params = ["name", "f", "node1", "node2"]
        values = p[2:-1]

        self.lenses.append(dict(zip(params, values)))

    def p_amplitude_detector(self, p):
        '''instruction : AMPLITUDE_DETECTOR STRING NUMBER NUMBER NUMBER STRING end
                       | AMPLITUDE_DETECTOR STRING NUMBER STRING end'''
        params = ["name", "n", "m", "f", "node"]
        values = p[2:-1]

        if len(values) == 3:
            # Mode numbers not specified.
            values.insert(1, None)
            values.insert(2, None)

        self.amplitude_detectors.append(dict(zip(params, values)))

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

        self.photo_detectors.append(dict(zip(params, values)))

    def p_cavity(self, p):
        '''instruction : CAVITY STRING STRING STRING STRING STRING end'''
        params = ["name", "component1", "node1", "component2", "node2"]
        values = p[2:-1]

        self.cavities.append(dict(zip(params, values)))

    def p_constant(self, p):
        '''instruction : CONSTANT STRING NUMBER end
                       | CONSTANT STRING STRING end'''
        name = p[2]
        val = p[3]

        self.constants[name] = val

    def p_attribute(self, p):
        '''instruction : ATTRIBUTE STRING attribute_list end'''
        comp = p[2]
        attrs = p[3]

        self.attributes[comp] = attrs

    def p_variable(self, p):
        '''instruction : VARIABLE STRING STRING STRING end'''
        name = p[2]
        parameter = (p[3], p[4])

        self.variables[name] = parameter

    def p_function(self, p):
        '''instruction : FUNCTION STRING FUNCTIONSTRING end'''
        name = p[2]
        function_string = p[3]

        # Trim the starting "=" from the function string, and any whitespace
        self.functions[name] = function_string[1:].strip(string.whitespace)

    def p_lock(self, p):
        '''instruction : LOCK STRING NUMBER NUMBER NUMBER end'''
        params = ["name", "variable", "gain", "accuracy", "starred"]
        values = p[2:-1]

        if p[1].endswith("*"):
            values.append(True)
        else:
            values.append(False)
        self.locks.append(dict(zip(params, values)))

    def p_put(self, p):
        '''instruction : PUT STRING STRING NUMBER end'''
        params = ["component", "parameter", "variable", "starred"]
        values = p[2:-1]

        if p[1].endswith("*"):
            values.append(True)
        else:
            values.append(False)
        self.puts.append(dict(zip(params, values)))

    def p_noplot(self, p):
        '''instruction : NOPLOT STRING end'''
        params = ["output"]
        values = p[2:-1]

        self.noplots.append(dict(zip(params, values)))


class KatParserError(ValueError):
    """Kat file parser error"""
    def __init__(self, message, line=None, pos=None, **kwargs):
        if line is not None:
            line = int(line)
            if pos is not None:
                pos = int(pos)
                # add line number and position
                message = "{message} (line {line}, position {pos})".format(message=message,
                                                                           line=line, pos=pos)
            else:
                # add line number
                message = "{message} (line {line})".format(message=message, line=line)

        # prepend message
        message = "syntax error: {message}".format(message=message)

        super().__init__(message, **kwargs)
