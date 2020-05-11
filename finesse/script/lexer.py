# flake8: noqa

"""Finesse kat-script lexer."""

import logging
import re
from sly import Lexer

from finesse.script.spec import KatSpec

LOGGER = logging.getLogger(__name__)


def _number_str_to_obj(value):
    if re.match(".*[pnumkMGT]$", value):
        value = value.replace("p", "e-12")
        value = value.replace("n", "e-9")
        value = value.replace("u", "e-6")
        value = value.replace("m", "e-3")
        value = value.replace("k", "e3")
        value = value.replace("M", "e6")
        value = value.replace("G", "e9")
        value = value.replace("T", "e12")

    if "j" in value:
        value = complex(value)
    else:
        value = float(value)
        if value.is_integer():
            value = int(value)

    return value


class KatLEX(Lexer):
    """Kat lexer, default state."""

    tokens = {NAMESPACE, FIELD, NEWLINE}

    # Ignored patterns.
    ignore_comment = "#.*"

    def __init__(self):
        self.has_namespace = False
        self.parenthesis_nesting = []
        self.bracket_nesting = []
        self.errors = []

    def tokenize(self, *args, **kwargs):
        """Override parent method to add EOF detection support.

        https://github.com/dabeaz/sly/issues/53
        """
        yield from super().tokenize(*args, **kwargs)

        if self.parenthesis_nesting:
            # Unclosed parenthesis/parentheses.
            for character, lineno, index in self.parenthesis_nesting:
                self.errors.append((f"Unclosed '{character}'", lineno, index))

    @_(r"[ \t]+")
    def WHITESPACE(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        # Don't do anything with whitespace in this state.
        pass

    @_(r"\n+")
    def NEWLINE(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        self.lineno += t.value.count("\n")

    @_(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b")
    def ID(self, t):
        """ID token.

        Once we see the first non-namespace ID, we enter the parameter lexing state. That means
        that "model myname" will trigger the new state, since "model" is a namespace, but
        alternatively "myname" on its own will trigger it since "myname" is not a namespace. In the
        latter case the "model" namespace is assumed.
        """
        is_namespace_token = KatSpec().is_namespace(t.value)

        if not self.has_namespace and is_namespace_token:
            t.type = "NAMESPACE"
            self.has_namespace = True
        else:
            # We've already seen a NAMESPACE token, or the namespace is implied to be 'model' and
            # the user skipped straight to the FIELD token.
            if is_namespace_token:
                LOGGER.warning(
                    f"Field token '{t.value}' is also the name of a namespace. Ensure that this is "
                    f"what you want."
                )

            if not self.has_namespace:
                LOGGER.info("Assuming namespace is 'model'.")

            t.type = "FIELD"
            LOGGER.debug("Pushing state from KatLEX to KatParameterLEX")
            self.push_state(KatParameterLEX)

            # Reset the namespace flag.
            self.has_namespace = False

        LOGGER.debug((self.__class__.__name__, t.type, t.value))

        # We need a whitespace token next unless the line ends after this one, or if we have an
        # opening parenthesis.
        if t.type == "NAMESPACE" or (
            t.type == "FIELD" and self.text[self.index] not in ("\n", "(")
        ):
            LOGGER.debug("Pushing state from KatLEX to KatParameterLEX")
            self.push_state(KatWhitespaceLEX)

        return t

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (
                f"Instruction namespace or field '{command}' unrecognised",
                self.lineno,
                self.index,
            )
        )

        # Skip over the bad command.
        self.index += len(t.value)

        return t


class KatParameterLEX(Lexer):
    tokens = {
        REFERENCE,
        FUNCTION,
        CONSTANT,
        KEYWORD,
        ACTION,
        PARAMETER,
        ID,
        PLUS,
        MINUS,
        TIMES,
        DIVIDE,
        FLOORDIVIDE,
        POWER,
        COMMA,
        BOOLEAN,
        SINGLE_QUOTED_STRING,
        DOUBLE_QUOTED_STRING,
        LPAREN,
        RPAREN,
        LBRACKET,
        NUMBER,
    }

    literals = {"="}

    POWER = r"\*\*"  # Has to be above TIMES.
    TIMES = r"\*"
    FLOORDIVIDE = r"\/\/"  # Has to be above DIVIDE.
    DIVIDE = r"\/"
    COMMA = r"\,"
    REFERENCE = r"&[a-zA-Z_][a-zA-Z0-9_.]*\b"  # Has to be above ID.

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    def _post_match_rparen(self):
        # Characters which may follow a ).
        self._need_whitespace(exempt=("#", "\n", ")", ",", "+", "-", "*", "/"))

    def _post_match_rbracket(self):
        # Characters which may follow a ].
        self._need_whitespace(exempt=("#", "\n", ")", ",", "+", "-", "*", "/"))

    def _post_match_number(self):
        # Characters which may follow a number.
        self._need_whitespace(exempt=("#", "\n", ")", ",", "+", "-", "*", "/"))

    def _post_match_constant(self):
        # Characters which may follow a constant.
        self._need_whitespace(exempt=("#", "\n", ")", ",", "+", "-", "*", "/"))

    def _post_match_keyword(self):
        # Characters which may follow a keyword or constant.
        self._need_whitespace(exempt=("#", "\n", ")", "="))

    def _post_match_function(self):
        # Characters which may follow an action.
        self._need_whitespace(exempt=("#", "\n", "(", ")"))

    def _post_match_action(self):
        # Characters which may follow an action.
        self._need_whitespace(exempt=("#", "\n", "(", ")"))

    def _post_match_string(self):
        # Characters which may follow a string.
        self._need_whitespace(exempt=("#", "\n", ")"))

    def _post_match_parameter(self):
        # Characters which may follow a parameter.
        self._need_whitespace(exempt=("#", "\n", ")", "="))

    def _post_match_id(self):
        # Characters which may follow an ID.
        self._need_whitespace(exempt=("#", "\n", ")", "="))

    def _need_whitespace(self, exempt):
        """Push a whitespace matching state, if appropriate."""
        try:
            nextchar = self.text[self.index]
        except IndexError:
            # End of file.
            return

        if nextchar not in exempt:
            # The next character should be whitespace.
            LOGGER.debug("Pushing state from KatParameterLEX to KatWhitespaceLEX")
            self.push_state(KatWhitespaceLEX)

    @_(r"\n+")
    def NEWLINE(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        self.lineno += t.value.count("\n")

        if not self.parenthesis_nesting and not self.bracket_nesting:
            # Only yield a NEWLINE token and return to the lower state if we're outside of brackets.
            LOGGER.debug("Popping state from KatParameterLEX")
            self.pop_state()
            return t

    @_(r"true|false")
    def BOOLEAN(self, t):
        t.value = True if t.value == "true" else False
        return t

    # Two single quotes surrounding zero or more of "any character that's not a single quote, a
    # backslash, or a linebreak" or "a backslash followed by any character".
    @_(r"\'(?:[^\'\\\n]|\\.)*\'")
    def SINGLE_QUOTED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\r", "\r")
        t.value = t.value.replace("\\", "")
        # Get rid of the quotes.
        t.value = t.value[1:-1]

        self._post_match_string()

        return t

    # Two double quotes surrounding zero or more of "any character that's not a double quote, a
    # backslash, or a linebreak" or "a backslash followed by any character".
    @_(r"\"(?:[^\"\\\n]|\\.)*\"")
    def DOUBLE_QUOTED_STRING(self, t):
        # Get rid of escape characters.
        t.value = t.value.replace("\\n", "\n")
        t.value = t.value.replace("\\r", "\r")
        t.value = t.value.replace("\\", "")
        # Get rid of the quotes.
        t.value = t.value[1:-1]

        self._post_match_string()

        return t

    @_(r"\(")
    def LPAREN(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        self.parenthesis_nesting.append(("(", self.lineno, self.index))

        return t

    @_(r"\)")
    def RPAREN(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        try:
            assert self.parenthesis_nesting.pop()[0] == "("
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ')'", self.lineno, self.index))

        self._post_match_rparen()

        return t

    @_(r"\[")
    def LBRACKET(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        self.bracket_nesting.append(("[", self.lineno, self.index))

        LOGGER.debug("Pushing state from KatParameterLEX to KatArrayParameterLEX")
        self.push_state(KatArrayParameterLEX)

        return t

    # Number token including scientific notation, float, or +/- inf.
    # Loosely based on https://stackoverflow.com/a/658662/2251982.
    @_(
        r"(\B[+-])?inf",
        r"(\B[+-])?(?:0|[1-9]\d*)(?:\.\d*)?(?:[eE][+-]?\d+|[pnumkMGT])?j?",
    )
    def NUMBER(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        t.value = _number_str_to_obj(t.value)
        self._post_match_number()

        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"-")
    def MINUS(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"\+")
    def PLUS(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        return t

    # Since this uses quite a generic expression, this is last.
    @_(r"\b[a-zA-Z_][a-zA-Z0-9_.]*\b")
    def ID(self, t):
        spec = KatSpec()

        if t.value in spec.keywords:
            t.type = "KEYWORD"
            self._post_match_keyword()
        elif t.value in spec.constants:
            t.value = spec.constants[t.value]
            t.type = "CONSTANT"
            self._post_match_constant()
        elif t.value in spec.functions:
            t.value = spec.functions[t.value]
            t.type = "FUNCTION"
            self._post_match_function()
        elif t.value in spec.actions:
            t.type = "ACTION"
            self._post_match_action()
        elif "." in t.value:
            # This is a reference to another element's property like a pd's node.
            t.type = "PARAMETER"
            self._post_match_parameter()
        else:
            t.type = "ID"
            self._post_match_id()

        LOGGER.debug((self.__class__.__name__, t.type, t.value))

        return t

    def error(self, t):
        # Fuzzy attempt to get the full token.
        lines = t.value.splitlines()
        if lines and not lines[0]:
            # First character is a newline.
            invalid_token = "newline"
        else:
            invalid_token = lines[0].split()[0]
            invalid_token = f"'{invalid_token}'"

        self.errors.append((f"Unexpected {invalid_token}", self.lineno, self.index))

        # Skip over the bad command.
        self.index += len(t.value)

        LOGGER.debug("Popping state from KatParameterLEX")
        self.pop_state()

        return t


class KatArrayParameterLEX(Lexer):
    """Lexer to match array contents."""

    tokens = {COMMA, NUMBER, LBRACKET, RBRACKET}

    # Ignored patterns.
    ignore = " \t"
    ignore_comment = "#.*"

    COMMA = r"\,"

    # Number token including scientific notation, float, or +/- inf.
    # Loosely based on https://stackoverflow.com/a/658662/2251982.
    @_(
        r"(\B[+-])?inf",
        r"(\B[+-])?(?:0|[1-9]\d*)(?:\.\d*)?(?:[eE][+-]?\d+|[pnumkMGT])?j?",
    )
    def NUMBER(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        t.value = _number_str_to_obj(t.value)

        return t

    @_(r"\[")
    def LBRACKET(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        self.bracket_nesting.append(("[", self.lineno, self.index))
        return t

    @_(r"\]")
    def RBRACKET(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        try:
            assert self.bracket_nesting.pop()[0] == "["
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ']'", self.lineno, self.index))

        if not self.bracket_nesting:
            # We've reached the end of the topmost array.
            LOGGER.debug("Popping state from KatArrayParameterLEX")
            self.pop_state()
            self._post_match_rbracket()

        return t

    def error(self, t):
        # Fuzzy attempt to get the full token.
        lines = t.value.splitlines()
        if lines and not lines[0]:
            # Next character is a newline.
            if self.bracket_nesting:
                # There is an unclosed bracket and the next character is a newline.
                for character, lineno, index in self.bracket_nesting:
                    self.errors.append((f"Unclosed '{character}'", lineno, index))
            else:
                self.errors.append(
                    (f"Expected number or comma, got newline", self.lineno, self.index)
                )
        else:
            # Because we're in the array state, get rid of allowed tokens.
            invalid_token = lines[0].split()[0].rstrip(",]")
            invalid_token = f"'{invalid_token}'"
            self.errors.append(
                (
                    f"Expected number or comma, got {invalid_token}",
                    self.lineno,
                    self.index,
                )
            )

        # Skip over the bad command.
        self.index += len(t.value)

        LOGGER.debug("Popping state from KatArrayParameterLEX")
        self.pop_state()

        return t


class KatWhitespaceLEX(Lexer):
    """Lexer solely to match a single whitespace token then popping state."""

    tokens = {}

    @_(r"[ \t]+")
    def WHITESPACE(self, t):
        LOGGER.debug((self.__class__.__name__, t.type, t.value))
        LOGGER.debug("Popping state from KatWhitespaceLEX")
        self.pop_state()

    def error(self, t):
        # Fuzzy attempt to get the full token.
        lines = t.value.splitlines()
        if lines and not lines[0]:
            # First character is a newline.
            invalid_token = "newline"
        else:
            invalid_token = lines[0].split()[0]
            invalid_token = f"'{invalid_token}'"

        self.errors.append(
            (f"Expected whitespace, got {invalid_token}", self.lineno, self.index)
        )

        # Skip over the bad command.
        self.index += len(t.value)

        LOGGER.debug("Popping state from KatWhitespaceLEX")
        self.pop_state()

        return t
