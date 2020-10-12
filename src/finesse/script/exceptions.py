"""Special exceptions for handling kat script.

For general exceptions, see :mod:`.finesse.exceptions`.
"""

from ..exceptions import FinesseException
from ..utilities.misc import option_list


class KatReferenceError(FinesseException):
    """Reference to a non-existent kat script element."""

    def __init__(self, element, model, kat_field=None):
        msg = f"'{element}' does not exist in the model"

        if kat_field is None:
            msg += f" (trying to access '{kat_field}' in {model!r})"

        super().__init__(msg)

        self.element = element
        self.kat_field = kat_field


class KatParserError(FinesseException):
    """Kat file parser error."""

    @classmethod
    def with_syntax_errors(cls, errors, script, **kwargs):
        """Create kat parser error with a message containing markers at the error positions.

        This should be used to indicate token errors, e.g. syntax errors, not model build errors.
        For model build errors, use :meth:`KatParserError.with_parsed_statement`.

        Parameters
        ----------
        errors : sequence
            A sequence containing tuples with each error message, its line, and the column where the
            invalid syntax begins. If the line is None, it is assumed to be at the end of the
            script. If the column is None, it is assumed to be unknown an a marker is not printed on
            the line below.

        script : str
            The kat script containing the invalid instructions.

        Returns
        -------
        :class:`KatParserError`
            The parser error.
        """
        message_lines = []

        for error_msg, lineno, index in errors:
            if lineno is None:
                # There is no lineno, as this was an end-of-file error, so assume error was on last
                # non-empty line.
                lines = script.splitlines()
                lineno = len(lines)
                line = lines[-1]
                column = len(script) - 1
            else:
                line = script.splitlines()[lineno - 1]
                column = cls.find_column(script, index) if index is not None else None

            error_pos = f"{lineno}:{column}" if column is not None else f"{lineno}"

            message_lines.append(f"line {error_pos}: {error_msg}")
            message_lines.append(line)

            if column is not None:
                # Add marker at token syntax error position.
                message_lines.append(" " * (column - 1) + "^")

        message = "\n".join(message_lines)
        return cls(message, **kwargs)

    @classmethod
    def with_syntax_error(cls, error_msg, lineno, column, *args, **kwargs):
        """Convenience wrapper for :meth:`.with_syntax_errors` when there is only one error."""
        return cls.with_syntax_errors(((error_msg, lineno, column),), *args, **kwargs)

    @classmethod
    def with_namespace_syntax_error(cls, exception, field, *args, **kwargs):
        # The namespace was not found. Try to figure out what the user meant.
        from .spec import KatSpec

        possibilities = [
            f"'{guess}'" for guess in KatSpec().match_fuzzy_namespace(field)
        ]

        msg = str(exception)

        if possibilities:
            msg += f" Perhaps you meant {option_list(possibilities)}?"

        return cls.with_syntax_error(msg, *args, **kwargs)

    @classmethod
    def with_parsed_statement(cls, exception_or_message, statement, script, **kwargs):
        """Create kat parser error with an existing exception or message, when handling a parsed \
        statement.

        This should be used to indicate parser errors, e.g. model build errors, not syntax errors.
        For syntax errors, use :meth:`KatParserError.with_syntax_errors`.

        Parameters
        ----------
        exception_or_message : Exception or str
            The original exception from which to make the message, or the message.

        statement : :class:`~finesse.script.parser.ParsedStatement`
            The offending statement.

        script : str
            The original script.

        Returns
        -------
        :class:`KatParserError`
            The parser error.
        """
        from finesse.script.parser import FunctionClosure

        message_lines = []

        # Detect inappropriate use of functions.
        func_substr = f"'{FunctionClosure.__name__}'"
        if isinstance(exception_or_message, TypeError) and func_substr in str(
            exception_or_message
        ):
            exception_or_message = str(exception_or_message).replace(
                func_substr, "expression"
            )

        error_msg = str(exception_or_message)
        lineno = statement.lineno

        if lineno is None:
            # There is no lineno, as this was an end-of-file error, so assume error was on last
            # non-empty line.
            lines = script.splitlines()
            lineno = len(lines)
            line = lines[-1]
        else:
            line = script.splitlines()[lineno - 1]

        message_lines.append(f"line {lineno}: {error_msg}")
        message_lines.append(line)

        message = "\n".join(message_lines)
        return cls(message, **kwargs)

    @classmethod
    def with_duplicate_statement(cls, statement, other_statement, script, **kwargs):
        """Create kat parser error for when a singular statement is defined more than once.

        Parameters
        ----------
        statement : :class:`~finesse.script.parser.ParsedStatement`
            The offending statement.

        other_statement : :class:`~finesse.script.parser.ParsedStatement`
            The other statement.

        script : str
            The original script.

        Returns
        -------
        :class:`KatParserError`
            The parser error.
        """
        if statement.lineno < other_statement.lineno:
            # Ensure the line shown is the latter statement.
            statement, other_statement = other_statement, statement

        return cls.with_parsed_statement(
            f"The instruction '{statement.user_instruction}' can only be specified once "
            f"(also specified on line {other_statement.lineno})",
            statement,
            script,
            **kwargs,
        )

    @classmethod
    def with_cyclic_statements(cls, cycles, **kwargs):
        """Create kat parser error for when statements contain references to each other.

        Parameters
        ----------
        cycles : list of lists containing :class:`~finesse.script.parser.ParsedStatement`
            The offending statements, organised into lists of cycles, with each cycle being a list
            of the nodes in that cycle.

        Returns
        -------
        :class:`KatParserError`
            The parser error.
        """
        statements_info = []

        for cycle_statements in cycles:
            if len(cycle_statements) == 1:
                # This is a self-reference.
                statements_info.append(
                    f"'{cycle_statements[0].user_instruction}' "
                    f"(self-reference; line {cycle_statements[0].lineno})"
                )
            else:
                stmts = option_list(
                    [f"'{stmt.user_instruction}'" for stmt in cycle_statements], "and"
                )
                lines = option_list([stmt.lineno for stmt in cycle_statements], "and")

                statements_info.append(f"{stmts} (lines {lines})")

        return cls(
            f"There are statements containing references to each other, which are not allowed: "
            f"{'; '.join(statements_info)}",
            **kwargs,
        )

    @staticmethod
    def find_column(text, index):
        last_cr = text.rfind("\n", 0, index)
        if last_cr < 0:
            last_cr = 0
        column = index - last_cr
        return column


class NamespaceNotFoundError(ValueError):
    """Indicates that a namespace has not been found in those registered in :class:`.KatSpec`.

    This is intended to be caught by code somewhere, so doesn't inherit from
    :class:`.FinesseException`.
    """


class FieldAmbiguousError(ValueError):
    """Indicates that a field resolves to more than one namespace.

    This is intended to be caught by code somewhere, so doesn't inherit from
    :class:`.FinesseException`.
    """

    def __init__(self, field, namespaces):
        self.field = field
        self.namespaces = namespaces

        super().__init__(f"Cannot resolve ambiguous field '{field}'.")
