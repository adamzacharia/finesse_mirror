"""Custom exception types raised by different Finesse functions and class methods."""

import sys
import traceback
import re
from finesse.utilities.misc import Singleton, ngettext, option_list


try:
    from IPython.core.ultratb import AutoFormattedTB
except ImportError:
    AutoFormattedTB = None


def _is_interactive():
    """Checks if Finesse is run from an interactive shell"""
    try:
        shell = get_ipython().__class__.__name__
        if shell == "ZMQInteractiveShell":
            return True  # Jupyter notebook or qtconsole
        elif shell == "TerminalInteractiveShell":
            return True  # Terminal running IPython
        else:
            return False  # Other type (?)
    except NameError:
        return False  # Probably standard Python interpreter


class FinesseException(Exception):
    """The exception type which gets raised upon the failure
    of running an analysis."""


class ComponentNotConnected(Exception):
    pass


class ParameterLocked(Exception):
    pass


class NodeException(Exception):
    """Exception associated with :class:`.Node` related run-time errors.

    Objects of type `NodeException` store the error message as well as an optional reference to the
    node(s) which caused the exception to be raised.

    Parameters
    ----------
    message : str
        The error message.

    node : :class:`.Node`, optional
        A reference to the offending node(s), defaults to `None`. This can be a single node or a
        sequence of nodes.
    """

    def __init__(self, message, node=None):
        super().__init__(message)
        self.__node = node

    @property
    def node(self):
        """The node(s) responsible for raising this exception instance.

        :getter: Returns the node(s) (either a single :class:`.Node` object
                 or a sequence of these objects) responsible for the exception
                 (read-only).
        """
        return self.__node


class BeamTraceException(Exception):
    pass


class TotalReflectionError(Exception):
    """Exception indicating total reflection of a beam at a component when performing beam tracing.

    Parameters
    ----------
    message : str
        The error message.

    from_node, to_node : :class:`.Node`
        References to the offending source and target nodes, respectively.
    """

    def __init__(self, message, from_node=None, to_node=None):
        super().__init__(message)
        self.__from_node = from_node
        self.__to_node = to_node

    @property
    def coupling(self):
        """The tuple of (from, to) nodes responsible for the total reflection error.

        :getter: Returns the nodes responsible for the exception (read-only).
        """
        return (self.__from_node, self.__to_node)


class KatParserError(ValueError):  # __NODOC__
    """Kat file parser error"""

    def __init__(self, message, **kwargs):
        tb = TracebackHandler()
        if _is_interactive() and not tb.show_tb:
            head = "\t(use finesse.tb() to see the full traceback)\n"
        else:
            head = "\n"
        message = head + str(message)
        super().__init__(message, **kwargs)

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
    def with_unsupported_field(cls, statement, *args, **kwargs):
        """Create kat parser error for when an unsupported field is specified for a fixed field \
        namespace.

        Parameters
        ----------
        statement : :class:`~finesse.script.parser.ParsedStatement`
            The offending statement.

        Other Parameters
        ----------------
        script : str
            The kat script containing the invalid instructions.

        Returns
        -------
        :class:`KatParserError`
            The parser error.
        """
        from finesse.script.spec import KatSpec

        kat_spec = KatSpec()

        assert statement.namespace in kat_spec.fixed_field_adapters

        # Show available fields.
        available_fields = ", ".join(
            sorted(kat_spec.namespace_fields(statement.namespace))
        )

        return cls.with_syntax_error(
            f"'{statement.field}' is not a supported field of '{statement.namespace}' "
            f"(available fields: {available_fields})",
            *args,
            **kwargs,
        )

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

        if isinstance(exception_or_message, AssertionError):
            # Don't include the script details because it's likely not important.
            msg = (
                exception_or_message.args[0]
                if exception_or_message.args
                else "assertion error"
            )
            return cls(msg, **kwargs)

        # Detect inappropriate use of functions.
        func_substr = f"'{FunctionClosure.__name__}'"
        if isinstance(exception_or_message, TypeError) and func_substr in str(
            exception_or_message
        ):
            cls.interpret_exception(exception_or_message, statement)
            exception_or_message = str(exception_or_message).replace(
                func_substr, "expression"
            )

        if isinstance(exception_or_message, Exception):
            cls.interpret_exception(exception_or_message, statement)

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

    def _render_traceback_(self):
        """ use custom traceback in IPython/Jupyter"""
        tb = TracebackHandler()
        tb.store_tb()
        return tb.get_stb()

    @staticmethod
    def find_column(text, index):
        last_cr = text.rfind("\n", 0, index)
        if last_cr < 0:
            last_cr = 0
        column = index - last_cr
        return column

    @classmethod
    def interpret_exception(cls, exception, statement):
        """Try to interpret the thrown exception for a parsed statement and replace with some hints.

        This replaces the method part of the exception's error message (e.g. `__init__()` for
        components, or `Method.lambda0` for methods) with the namespace of the command being called.

        It also changes the number of arguments reported to be available for the command due to
        differences between supported kat script arguments and Python API arguments.

        Parameters
        ----------
        exception : Exception
            The thrown exception.

        statement : :class:`~finesse.script.parser.ParsedStatement`
            The offending statement.
        """
        if getattr(exception, "interpreted", False):
            # This exception was already interpreted. This prevents exceptions thrown by nested
            # actions from being reinterpreted in the context of the outermost action.
            return

        if not exception.args:
            # Nothing we can do.
            return

        # Replace the called method name with the instruction's canonical name.
        msg = re.sub(
            r"(\<lambda\>|\w+)\(\)",
            f"'{statement.user_instruction}'",
            exception.args[0],
        )

        try:
            adapter = statement.adapter
        except ValueError:
            # The adapter is not available, probably because it can't be determined from the user's
            # statement. There's not much we can do.
            adapter = None

        if adapter is not None:
            msg = cls._format_exception_msg_with_adapter(
                msg, exception, statement, adapter
            )

        if len(exception.args) >= 1:
            args = (msg, *exception.args[1:])
        else:
            args = (msg,)

        exception.args = args

        # Label that this exception was interpreted.
        exception.interpreted = True

    @classmethod
    def _format_exception_msg_with_adapter(cls, msg, exception, statement, adapter):
        """Format an exception message where the intended adapter has been determined."""
        if isinstance(exception, TypeError):
            if "positional argument" in msg:
                # Replace the message "'function' takes n positional arguments but m were given".
                matches = re.findall(r"\b[0-9]+\b", msg)

                args_supported = adapter.signature_type_nargs
                argstr = ngettext(args_supported, "argument", "arguments", sub=False)

                # Make list of supported arguments.
                arglist = ", ".join(adapter.signature_positional_args)

                if len(matches) == 2:
                    num_given = int(matches[1]) - adapter.signature_type_extra_nargs
                    wasstr = ngettext(num_given, "was", "were", sub=False)

                    msg = (
                        f"'{statement.user_instruction}' takes {args_supported} positional "
                        f"{argstr} ({arglist}) but {num_given} {wasstr} given"
                    )
                elif len(matches) == 3:
                    # There are a variable number of arguments supported by the method.
                    num_given = int(matches[2]) - adapter.signature_type_extra_nargs
                    wasstr = ngettext(num_given, "was", "were", sub=False)

                    msg = (
                        f"'{statement.user_instruction}' takes up to {args_supported} positional "
                        f"arguments ({arglist}) but {num_given} {wasstr} given"
                    )
            # Replace the message "'function' got an unexpected keyword argument 'k'".
            elif "unexpected keyword argument" in msg:
                kwarglist = ", ".join(adapter.signature_keyword_args)
                msg = f"{msg} (available keyword arguments: {kwarglist})"

        return msg


class KatReferenceError(Exception):
    """Reference to a non-existent kat script element."""

    def __init__(self, element, model, kat_field=None):
        msg = f"'{element}' does not exist in the model"

        if kat_field is None:
            msg += f" (trying to access '{kat_field}' in {model!r})"

        super().__init__(msg)

        self.element = element
        self.kat_field = kat_field


class TracebackHandler(metaclass=Singleton):
    """Handler for user errors during parse and build.

    This detects the environment within which the user is running Finesse - either a normal Python
    terminal or script or within IPython or JupyterLab. Depending on the environment, either
    complete tracebacks are shown or else only the error message.

    The behaviour of this handler can be configured globally using :meth:`finesse.show_tracebacks`.

    This is a singleton.
    """

    def __init__(self):
        self.show_tb = False
        self.etype = None
        self.evalue = None
        self.tb = None
        self.stb = None
        self.text = None

        if AutoFormattedTB is not None:
            a = AutoFormattedTB(mode="Context", color_scheme="Neutral", tb_offset=1)
        else:
            a = None

        self.a = a

    def store_tb(self):
        self.etype, self.evalue, self.tb = sys.exc_info()

        if AutoFormattedTB is not None:
            self.stb = self.a.structured_traceback(
                self.etype, self.evalue, self.tb, tb_offset=1
            )
            self.text = self.a.stb2text(self.stb)
        else:
            self.text = traceback.format_exc()

    def get_stb(self):
        if self.show_tb:
            return self.stb
        else:
            return self.stb[-1:]

    def get_text(self):
        return self.text

    def show_last(self):
        print(self.text)
