"""Custom exception types raised by different
Finesse functions and class methods.
"""

import sys
import traceback
import re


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

    def __init__(self, message, from_node, to_node):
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

    expected = {}

    def __init__(self, message, **kwargs):
        tb = tracebacks()
        if _is_interactive() and not tb.show_tb:
            head = "     (use finesse.tb() to see the full traceback)\n"
        else:
            head = "\n"
        message = head + str(message)
        super().__init__(message, **kwargs)

    @classmethod
    def with_lines_and_columns(cls, errors, script, **kwargs):
        """Create kat parser error with a message containing markers at the error positions.

        Parameters
        ----------
        errors : sequence
            A sequence containing tuples with each error message, its line, and the column where the
            invalid syntax begins. If the line is None, it is assumed to be at the end of the
            script. If the column is None, it is assumed to be unknown an a marker is not printed on
            the line below.
        script : str
            The kat script containing the invalid instructions.
        """
        message_lines = []

        for error_msg, lineno, idx in errors:
            if lineno is None:
                # There is no lineno, as this was an end-of-file error,
                # so assume error was on last non-empty line
                lines = re.findall(r"[^\s]", script)
                line = lines[-1]
                lineno = len(lines)
                column = len(script) - 1
            else:
                line = script.split("\n")[lineno - 1]
                if idx is None:
                    column = None
                else:
                    column = cls.find_column(script, idx)

            expected = ""

            for pattern, exp in cls.expected.items():
                if exp is not None and re.match(pattern, line) is not None:
                    expected = f", expected '{exp}'"
                    break

            if column is not None:
                error_pos = f"{lineno}:{column}"
            else:
                error_pos = f"{lineno}"

            message_lines.append(f"line {error_pos}: {error_msg}{expected}")
            message_lines.append(line)

            if column is not None:
                message_lines.append(" " * (column - 1) + "^")

        return cls("\n".join(message_lines), **kwargs)

    def _render_traceback_(self):
        """ use custom traceback in IPython/Jupyter"""
        tb = tracebacks()
        tb.store_tb()
        return tb.get_stb()

    @staticmethod
    def find_column(text, index):
        last_cr = text.rfind("\n", 0, index)
        if last_cr < 0:
            last_cr = 0
        column = index - last_cr
        return column


class tracebacks:
    """ Singleton for handling tracebacks on user errors during parse and build"""

    __instance = None

    def __new__(cls):
        if tracebacks.__instance is None:
            tracebacks.__instance = object.__new__(cls)
            tracebacks.__instance.show_tb = False
            tracebacks.__instance.etype = None
            tracebacks.__instance.evalue = None
            tracebacks.__instance.tb = None
            tracebacks.__instance.stb = None
            tracebacks.__instance.text = None
            tracebacks.__instance.a = None
            if AutoFormattedTB is not None:
                tracebacks.__instance.a = AutoFormattedTB(
                    mode="Context", color_scheme="Neutral", tb_offset=1
                )

        return tracebacks.__instance

    def __init__(self):
        pass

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
