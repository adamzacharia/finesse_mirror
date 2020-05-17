# flake8: noqa

"""Finesse kat-script lexer."""

import logging
import re
from sly import Lexer

from .spec import KatSpec

LOGGER = logging.getLogger(__name__)


# TODO: use special log formatter here?
def _do_log(t, skipped=False):
    if not LOGGER.isEnabledFor(logging.DEBUG):
        return

    ws = " " * (30 - len(t.type))
    value = str(t.value).replace("\n", r"\n")

    extra = " (skipped)" if skipped else ""

    LOGGER.debug(f" lexer: {t.type}{ws}'{value}'{extra}")


def normalise_whitespace(tokens):
    """Normalise the multi-line parameter whitespace tokens in the stream.

    This ignores successive whitespace tokens, and whitespace before and after token sequences
    inside parentheses and brackets. This greatly simplifies the parser rules.
    """
    tokens = iter(tokens)
    previous_token = None
    current_token = next(tokens)  # throws StopIteration if empty.

    for next_token in tokens:
        skip = False

        if current_token.type == "WHITESPACE":
            if previous_token is not None:
                if previous_token.type in (
                    "NEWLINE",
                    "WHITESPACE",
                    "LPAREN",
                    "LBRACKET",
                ):
                    skip = True
            if next_token is not None:
                if next_token.type in ("NEWLINE", "WHITESPACE", "RPAREN", "RBRACKET"):
                    skip = True

        _do_log(current_token, skipped=skip)

        if not skip:
            yield current_token

            # Only set the current token to the previous token if we've yielded it.
            previous_token = current_token

        current_token = next_token

    # Yield the last token.
    yield current_token


def neighbours(iterable):
    """Yield the previous and next values in addition to the current value from iterable.

    Based on https://stackoverflow.com/a/323910/2251982.
    """
    iterator = iter(iterable)
    prev_item = None
    current_item = next(iterator)  # throws StopIteration if empty.
    for next_item in iterator:
        yield prev_item, current_item, next_item
        prev_item, current_item = current_item, next_item
    yield prev_item, current_item, None


def _number_str_to_obj(value):
    if "j" in value:
        value = complex(value)
    else:
        if re.match(".*[pnumkMGT]$", value):
            value = value.replace("p", "e-12")
            value = value.replace("n", "e-9")
            value = value.replace("u", "e-6")
            value = value.replace("m", "e-3")
            value = value.replace("k", "e3")
            value = value.replace("M", "e6")
            value = value.replace("G", "e9")
            value = value.replace("T", "e12")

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
        # For detecting the namespace and field.
        self._has_namespace = False

        # For parameter lists.
        self.parenthesis_nesting = []
        self.bracket_nesting = []
        self.errors = []

    def tokenize(self, *args, **kwargs):
        """Selectively yield tokens.

        This ignores subsequent whitespace tokens to simplify the parser and checks for an
        unexpected end of file condition.
        """
        yield from normalise_whitespace(super().tokenize(*args, **kwargs))

        if self.parenthesis_nesting:
            # There are unclosed parenthesis/parentheses.
            for character, lineno, index in self.parenthesis_nesting:
                self.errors.append((f"Unclosed '{character}'", lineno, index))

    @_(r"[a-zA-Z_][a-zA-Z0-9_]*")
    def ID(self, t):
        """ID token.

        Once we see the first non-namespace ID, we enter the parameter lexing state. That means
        that "model myname" will trigger the new state, since "model" is a namespace, but
        alternatively "myname" on its own will trigger it since "myname" is not a namespace. In the
        latter case the "model" namespace is assumed.
        """
        is_namespace_token = KatSpec().is_namespace(t.value)

        if not self._has_namespace and is_namespace_token:
            t.type = "NAMESPACE"
            self._has_namespace = True
        else:
            # We've already seen a NAMESPACE token, or the namespace is implied to be 'model' and
            # the user skipped straight to the FIELD token.
            if is_namespace_token:
                LOGGER.warning(
                    f"Field token '{t.value}' is also the name of a namespace. Ensure that this is "
                    f"what you want."
                )

            t.type = "FIELD"
            LOGGER.debug("Pushing state from KatLEX to KatParameterLEX")
            self.push_state(KatParameterLEX)

            # Reset flags.
            self._has_namespace = False

        return t

    @_(r"[ \t]+")
    def WHITESPACE(self, t):
        # Only care about whitespace if we have a namespace.
        if self._has_namespace:
            return t

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")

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
        WHITESPACE,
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
        NONE,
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

    ignore_comment = "#.*"

    @_(r"none")
    def NONE(self, t):
        t.value = None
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

        return t

    @_(r"\(")
    def LPAREN(self, t):
        self.lineno += t.value.count("\n")
        self.parenthesis_nesting.append(("(", self.lineno, self.index))

        return t

    @_(r"\)")
    def RPAREN(self, t):
        self.lineno += t.value.count("\n")

        try:
            assert self.parenthesis_nesting.pop()[0] == "("
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ')'", self.lineno, self.index))

        return t

    @_(r"\[")
    def LBRACKET(self, t):
        self.lineno += t.value.count("\n")
        self.bracket_nesting.append(("[", self.lineno, self.index))

        LOGGER.debug("Pushing state from KatParameterLEX to KatArrayParameterLEX")
        self.push_state(KatArrayParameterLEX)

        return t

    # We have to match the most complicated expressions with higher precedence to avoid splitting
    # complex numbers like "1.23+10j" into separate tokens.
    @_(
        # Complex numbers without SI prefices.
        r"[+-]?(inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+)?)[+-](inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+)?)j",
        # Real or imaginary numbers with optional SI prefices (unless infinity).
        r"[+-]?(inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+|[pnumkMGT])?)j?",
    )
    def NUMBER(self, t):
        t.value = _number_str_to_obj(t.value)
        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"-")
    def MINUS(self, t):
        return t

    # This has to be a method because we want NUMBER to take precedence.
    @_(r"\+")
    def PLUS(self, t):
        return t

    # Since this uses quite a generic expression, this is last.
    @_(r"[a-zA-Z_][a-zA-Z0-9_.]*")
    def ID(self, t):
        spec = KatSpec()

        if t.value in spec.keywords:
            t.type = "KEYWORD"
        elif t.value in spec.constants:
            t.value = spec.constants[t.value]
            t.type = "CONSTANT"
        elif t.value in spec.functions:
            t.value = spec.functions[t.value]
            t.type = "FUNCTION"
        elif t.value in spec.actions:
            t.type = "ACTION"
        elif "." in t.value:
            # This is a reference to another element's property like a pd's node.
            t.type = "PARAMETER"
        else:
            t.type = "ID"

        return t

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")

        if not self.parenthesis_nesting and not self.bracket_nesting:
            # Only yield a NEWLINE token and return to the lower state if we're outside of brackets.
            LOGGER.debug("Popping state from KatParameterLEX")
            self.pop_state()
            return t

    @_(r"[ \t]+")
    def WHITESPACE(self, t):
        return t

    def error(self, t):
        # Fuzzy attempt to get the full token.
        lines = t.value.splitlines()
        invalid_token = lines[0].split()[0]

        self.errors.append(
            (f"'{invalid_token}' is not valid syntax", self.lineno, self.index)
        )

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

    # We have to match the most complicated expressions with higher precedence to avoid splitting
    # complex numbers like "1.23+10j" into separate tokens.
    @_(
        # Complex numbers without SI prefices.
        r"[+-]?(inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+)?)[+-](inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+)?)j",
        # Real or imaginary numbers with optional SI prefices (unless infinity).
        r"[+-]?(inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+|[pnumkMGT])?)j?",
    )
    def NUMBER(self, t):
        t.value = _number_str_to_obj(t.value)
        return t

    @_(r"\[")
    def LBRACKET(self, t):
        self.bracket_nesting.append(("[", self.lineno, self.index))
        return t

    @_(r"\]")
    def RBRACKET(self, t):
        try:
            assert self.bracket_nesting.pop()[0] == "["
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ']'", self.lineno, self.index))

        if not self.bracket_nesting:
            # We've reached the end of the topmost array.
            LOGGER.debug("Popping state from KatArrayParameterLEX")
            self.pop_state()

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
