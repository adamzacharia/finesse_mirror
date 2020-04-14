"""Custom exception types raised by different
Finesse functions and class methods.
"""

import sys
import traceback
import re


# adf: is this the right way to access the Tracebacks object
import finesse

try:
    from IPython.core.ultratb import AutoFormattedTB
except ImportError:
    AutoFormattedTB = None

# see https://github.com/ipython/ipython/blob/6.3.1/IPython/core/interactiveshell.py#L1860-L1863

# Another solution
# https://stackoverflow.com/questions/46222753/how-do-i-suppress-tracebacks-in-jupyter
"""
import sys
ipython = get_ipython()

def hide_traceback(exc_tuple=None, filename=None, tb_offset=None,
                   exception_only=False, running_compiled_code=False):
    etype, value, tb = sys.exc_info()
    return ipython._showtraceback(etype, value, ipython.InteractiveTB.get_exception_only(etype, value))

ipython.showtraceback = hide_traceback
"""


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

    _message = "\n"

    def __init__(self, errors, text, **kwargs):
        message = "\n"
        for error in errors:
            lineno = error[1]
            idx = error[2]
            if lineno is None:
                # There is no lineno, as this was an end-of-file error,
                # so assume error was on last non-empty line
                line = re.findall(r"[^\s]", text)[-1]
                pos = len(text) - 1
            else:
                line = text.split("\n")[lineno - 1]
                pos = self.find_column(text, idx)
            expected = ""
            for pattern, exp in self.expected.items():
                if exp is not None and re.match(pattern, line) is not None:
                    expected = f", expected '{exp}'"
                    break
            message += f"{lineno}:{pos}: " + error[0] + expected + "\n"
            message += line + "\n"
            message += " " * (pos - 1) + "^\n"
        self._message = message
        super().__init__(message.rstrip("\n"), **kwargs)

    def _render_traceback_(self):
        """ use custom traceback in IPython/Jupyter"""
        finesse.Tracebacks.store_tb()
        return finesse.Tracebacks.get_stb()

    @staticmethod
    def find_column(text, index):
        last_cr = text.rfind("\n", 0, index)
        if last_cr < 0:
            last_cr = 0
        column = index - last_cr
        return column

    expected = {}


class tracebacks:
    """ In Handling tracebacks for user errors during parse and build"""

    def __init__(self):
        self.etype = None
        self.evalue = None
        self.tb = None
        self.stb = None
        self.text = None
        self.show_tb = False

        self.a = None
        if AutoFormattedTB is not None:
            self.a = AutoFormattedTB(
                mode="Context", color_scheme="Neutral", tb_offset=1
            )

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
