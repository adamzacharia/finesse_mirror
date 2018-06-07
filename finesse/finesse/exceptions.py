"""Custom exception types raised by different
Finesse functions and class methods.
"""

class NodeException(Exception):
    """
    Custom exception type associated with :class:`.Node` related
    run-time errors.

    Objects of type `NodeException` store the error message as well
    as an optional reference to the node(s) which caused the exception
    to be raised.
    """
    def __init__(self, message, node=None):
        """Constructs a new instance of `Node` with the specified properties.

        Parameters
        ----------
        message : str
            The error message.

        node : :class:`.Node`, optional
            A reference to the offending node(s), defaults to `None`. This can
            be a single node or a sequence of nodes.
        """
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