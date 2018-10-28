"""
Kat file parser.
"""

import abc
import logging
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

    # Component type tokens.
    reserved = {
        "l": "LASER",
        "s": "SPACE",
        "m": "MIRROR",
        "m1": "MIRROR",
        "m2": "MIRROR",
        "ad": "AMPLITUDE_DETECTOR",
        "pd": "PHOTO_DETECTOR_0",
        "pd0": "PHOTO_DETECTOR_0",
        "pd1": "PHOTO_DETECTOR_1",
        "pd2": "PHOTO_DETECTOR_2",
        "pd3": "PHOTO_DETECTOR_3",
        "pd4": "PHOTO_DETECTOR_4",
        "pd5": "PHOTO_DETECTOR_5"
    }

    # Top level tokens.
    tokens = [
        "STRING", # strings in component definitions
        "NUMBER", # numbers in component definitions
        "NEWLINE",
        "EOF"
    ]

    # Add component type tokens.
    tokens += set(reserved.values()) # use set to get unique values

    # Ignore spaces and tabs.
    t_ignore = ' \t'

    # Ignore comments.
    t_ignore_COMMENT = r'\#.*'

    # Number token including scientific notation, float, or +/- inf (all states).
    t_ANY_NUMBER = r'-?(inf|(\d+\.\d*|\d*\.\d+|\d+)([eE]-?\d*\.?\d*)?)'

    def __init__(self):
        self._previous_newline_position = None
        # Default simulation components.
        self.lasers = []
        self.spaces = []
        self.mirrors = []
        self.amplitude_detectors = []
        self.photo_detectors = []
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
        r'[a-zA-Z_][a-zA-Z0-9_]*'
        t.type = self.reserved.get(t.value.lower())
        # Begin component parameter parsing state.
        t.lexer.push_state("component")
        return t

    # Component strings, i.e. any word that doesn't begin with a number (component state).
    def t_component_STRING(self, t):
        r'[a-zA-Z_][a-zA-Z0-9_]*'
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

                # productions always end with newlines, so errors in productions are on previous
                # lines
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
        '''instruction : PHOTO_DETECTOR_0 STRING STRING end
                       | PHOTO_DETECTOR_1 STRING NUMBER NUMBER STRING end
                       | PHOTO_DETECTOR_2 STRING NUMBER NUMBER NUMBER NUMBER STRING end
                       | PHOTO_DETECTOR_3 STRING NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER STRING end
                       | PHOTO_DETECTOR_4 STRING NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER STRING end
                       | PHOTO_DETECTOR_5 STRING NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER NUMBER STRING end'''
        # Parameters shared by all photodetectors.
        params = ["name", "node"]
        values = p[2:-1]

        if len(values) > 2:
            # At least 1 demodulation.
            params.insert(1, "f1")
            params.insert(2, "phase1")
        if len(values) > 4:
            # At least 2 demodulations.
            params.insert(3, "f2")
            params.insert(4, "phase2")
        if len(values) > 6:
            # At least 3 demodulations.
            params.insert(5, "f3")
            params.insert(6, "phase3")
        if len(values) > 8:
            # At least 4 demodulations.
            params.insert(7, "f4")
            params.insert(8, "phase4")
        if len(values) > 10:
            # 5 demodulations.
            params.insert(9, "f5")
            params.insert(10, "phase5")

        self.photo_detectors.append(dict(zip(params, values)))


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
