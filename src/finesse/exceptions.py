"""Custom exception types raised by different Finesse functions and class methods."""

import sys
import traceback
from .utilities.misc import Singleton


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
    """The exception type which gets raised upon a Finesse failure.

    This identifies whether the current session is interactive or not, and consequently sets the
    level of verbosity. This can be overridden by calling :meth:`finesse.show_tracebacks` with
    ``True``.
    """

    def __init__(self, message, **kwargs):
        if _is_interactive() and not TracebackHandler().show_tb:
            head = "\t(use finesse.tb() to see the full traceback)\n"
        else:
            head = "\n"
        message = head + str(message)
        super().__init__(message, **kwargs)

    def _render_traceback_(self):
        """ use custom traceback in IPython/Jupyter"""
        tb = TracebackHandler()
        tb.store_tb()
        return tb.get_stb()


class ComponentNotConnected(FinesseException):
    pass


class ParameterLocked(FinesseException):
    pass


class NodeException(FinesseException):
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


class BeamTraceException(FinesseException):
    pass


class TotalReflectionError(FinesseException):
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
