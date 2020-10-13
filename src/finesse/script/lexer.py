# flake8: noqa

"""Finesse kat-script lexer."""

import logging
import re
from collections import deque
from sly import Lexer

from .spec import KatSpec
from .exceptions import KatParserError, DirectiveNotFoundError
from ..utilities.misc import option_list

LOGGER = logging.getLogger(__name__)


# TODO: use special log formatter here?
def _do_log(t):
    ws = " " * (30 - len(t.type))
    value = str(t.value).replace("\n", r"\n")
    LOGGER.debug(f" lexer: {t.type}{ws}'{value}'")


def emit_token_logs(tokens):
    for token in tokens:
        _do_log(token)
        yield token


def normalise_whitespace(tokens):
    """Normalise the whitespace in the token stream.

    This ignores whitespace in the following conditions:

    * Whitespace following whitespace.

    * Whitespace before and after tokens inside parentheses and brackets.

    * Whitespace around commas inside lists like arrays and functions.

    This normalisation process greatly simplifies the parser rules.
    """
    tokens = iter(tokens)

    def remove_outer(queue, remove_tokens):
        """Remove the specified tokens from the outside of the specified queue.

        So remove_outer([A A B C A D E A A A B A], [A, B]) will become [C A D E].
        """
        for token in list(queue):
            if token.type not in remove_tokens:
                break
            queue.popleft()
        for token in list(reversed(queue)):
            if token.type not in remove_tokens:
                break
            queue.pop()

    def tokenise_parenthesis_group(opening_token, closing_token_type):
        queue = deque([opening_token])

        multi_line_mode = False

        for token in tokens:
            if token.type == "LPAREN":
                queue.extend(tokenise_parenthesis_group(token, "RPAREN"))
            elif token.type == "LBRACKET":
                queue.extend(tokenise_parenthesis_group(token, "RBRACKET"))
            else:
                if len(queue) == 1 and token.type == "WHITESPACE":
                    # Skip whitespace immediately after the opening parenthesis.
                    continue

                queue.append(token)

                if token.type == "NEWLINE" and queue[-2].type == "LPAREN":
                    # This is the start of multi-line mode.
                    multi_line_mode = True
                elif token.type == closing_token_type:
                    # End of this group.
                    if multi_line_mode:
                        # Convert the opening and closing parentheses types.
                        opening_token = queue.popleft()
                        opening_token.type = "MULTILINESTART"
                        closing_token = queue.pop()
                        closing_token.type = "MULTILINEEND"

                        yield opening_token

                        # Get rid of whitespace and newlines on the outside (before or after ")" and
                        # "(", respectively).
                        remove_outer(queue, ("WHITESPACE", "NEWLINE"))

                        # Deduplicate whitespace between non-whitespace tokens.
                        last_token = None
                        for group_token in queue:
                            if group_token.type == "NEWLINE":
                                # Convert to whitespace.
                                group_token.type = "WHITESPACE"

                            if (
                                last_token is not None
                                and group_token.type == "WHITESPACE"
                                and last_token.type == "WHITESPACE"
                            ):
                                # Skip duplicate whitespace.
                                continue

                            yield group_token

                            last_token = group_token

                        yield closing_token
                    else:
                        # This is an expression or array, so ignore whitespace.
                        yield from [t for t in queue if t.type != "WHITESPACE"]

                    # This group tokeniser is finished.
                    return

    queue = deque()
    last_token = None

    for token in tokens:
        if token.type == "LPAREN":
            queue.extend(tokenise_parenthesis_group(token, "RPAREN"))
            last_token = None
        elif token.type == "LBRACKET":
            queue.extend(tokenise_parenthesis_group(token, "RBRACKET"))
            last_token = None
        elif (
            last_token is not None
            and token.type == "WHITESPACE"
            and last_token.type == "WHITESPACE"
        ):
            # Ignore duplicate whitespace.
            continue
        else:
            queue.append(token)

            if token.type == "NEWLINE":
                # This is the end of the instruction.
                newline = queue.pop()

                # Get rid of whitespace on the outside (before or after ")" and "(", respectively).
                remove_outer(queue, ("WHITESPACE",))

                while queue:
                    yield queue.popleft()

                yield newline
                last_token = None
            else:
                last_token = token

    # In case there's an unclosed parenthesis, yield what's left.
    yield from queue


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


class KatLexer(Lexer):
    """Kat lexer, default state."""

    tokens = {PREAMBLE, NEWLINE}

    # Ignored patterns.
    ignore_comment = "#.*"

    def __init__(self):
        # For detecting the directive and name.
        self._has_directive = False

        # For keeping track of parameter lists.
        self.nesting = []

        # Errors during tokenising. These are stored in a running list rather than being thrown
        # immediately because some later errors can offer more information than earlier errors, such
        # as a missing closing bracket (where the first error would be the unexpected end of the
        # file). The errors should be added as (error, line, column) tuples.
        self.errors = []

    def tokenize(self, *args, **kwargs):
        """Selectively yield tokens.

        This ignores various whitespace tokens to simplify the parser and checks for an unexpected
        end of file condition.
        """
        # Tokenise the script.
        tokens = super().tokenize(*args, **kwargs)
        # Ignore various whitespace.
        tokens = normalise_whitespace(tokens)

        if LOGGER.isEnabledFor(logging.DEBUG):
            tokens = emit_token_logs(tokens)

        yield from tokens

        if self.nesting:
            # There are unclosed parenthesis/parentheses.
            for character, lineno, index in self.nesting:
                self.errors.append((f"Unclosed '{character}'", lineno, index))

    @_(r"[a-zA-Z_][a-zA-Z0-9_]*")
    def PREAMBLE(self, t):
        """PREAMBLE token.

        If the PREAMBLE is a registered directive, and we've not yet seen a directive token, the
        token is assumed to be the directive. If we've seen a directive already, we assume it's
        instead the directive's corresponding name, whereupon we enter the parameter lexing state.
        """
        try:
            adapter = KatSpec().directives[t.value]
        except KeyError:
            # Not a directive.
            adapter = None

        if not self._has_directive:
            if adapter is not None:
                self._has_directive = True

                if not adapter.named:
                    # No need to wait for a name.
                    LOGGER.debug("Pushing state from KatLexer to KatParameterLexer")
                    self.push_state(KatParameterLexer)

                    # Reset flags.
                    self._has_directive = False
            else:
                raise DirectiveNotFoundError(t.value, t.lineno, t.index)
        else:
            # We've already seen a directive, so this must be its name.
            if adapter is not None:
                LOGGER.warning(
                    f"Name '{t.value}' is also the name of a directive, which may lead to "
                    f"confusion."
                )

            LOGGER.debug("Pushing state from KatLexer to KatParameterLexer")
            self.push_state(KatParameterLexer)

            # Reset flags.
            self._has_directive = False

        return t

    @_(r"[ \t]+")
    def WHITESPACE(self, t):
        # Only care about whitespace if we have seen a directive.
        if self._has_directive:
            return t

    @_(r"\n+")
    def NEWLINE(self, t):
        self.lineno += t.value.count("\n")

    def error(self, t):
        command = t.value.splitlines()[0].split(" ")[0]
        self.errors.append(
            (
                f"Instruction directive '{command}' unrecognised",
                self.lineno,
                self.index,
            )
        )

        # Skip over the bad command.
        self.index += len(t.value)

        return t


class KatParameterLexer(Lexer):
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
        RBRACKET,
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
        self.nesting.append(("(", self.lineno, self.index))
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
        self.nesting.append(("[", self.lineno, self.index))
        return t

    @_(r"\]")
    def RBRACKET(self, t):
        try:
            assert self.nesting.pop()[0] == "["
        except (IndexError, AssertionError):
            self.errors.append((f"Extraneous ']'", self.lineno, self.index))

        return t

    @_(
        # Real or imaginary numbers with optional SI prefices (unless infinity).
        r"(inf|(0|[1-9]\d*)(\.\d*)?([eE][+-]?\d+|[pnumkMGT])?)j?",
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

        if not self.nesting:
            # Only yield a NEWLINE token and return to the lower state if we're outside of brackets.
            LOGGER.debug("Popping state from KatParameterLexer")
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

        LOGGER.debug("Popping state from KatParameterLexer")
        self.pop_state()

        return t
