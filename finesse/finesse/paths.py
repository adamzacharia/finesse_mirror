"""
Containers for paths traversed through a configuration.
"""

from finesse.components import Space

class OpticalPath(object):
    """A class representing a path traversing through optical
    connections of a :class:`.Model` instance.

    The underlying data stored by instances of this class are
    lists of two-element tuples containing optical nodes and
    the components that they connect into. This list is formatted
    as `[(from_node, to_comp)]` where `from_node` is an :class:`.OpticalNode`
    instance and `to_comp` can be any sub-class instance of :class:`.Connector`;
    `from_node` is then an input node to `to_comp`.

    A handle to the underlying list can be obtained through accessing the
    property :attr:`.OpticalPath.data`. This is not required for iterating
    through the path entries however, as this class provides iterator access
    itself.
    """
    def __init__(self, path):
        """Constructs a new `OpticalPath` instance using the specified
        `path` as the underlying data.

        Parameters
        ----------
        path : list
            A list of 2-tuples containing the path data; first element stores
            the :class:`.OpticalNode`, second element stores the component
            this node feeds into.
        """
        self.__path = path

    def __str__(self):
        s = ""
        for from_node, to_comp in self.__path:
            line = f"{from_node}\t->\t{to_comp}\n"
            s += line
            if from_node != self.__path[-1][0]:
                s += "\n".ljust(int(len(str(from_node))/2) - 1)
                s += "\u21e9\n\n"
        return s

    def __iter__(self):
        return iter(self.__path)

    def __next__(self):
        return next(self.__path)

    @property
    def data(self):
        """A handle to the underlying path data.

        :getter: Returns the list of 2-tuples containing the path data.
        """
        return self.__path

    @property
    def nodes_only(self):
        """The path data with only the :class:`.OpticalNode` sequence.

        :getter: Returns a list of the sequence of traversed optical nodes.
        """
        return [pair[0] for pair in self.__path]

    @property
    def components_only(self):
        """The path data with only the component sequence.

        :getter: Returns a list of the sequence of traversed components.
        """
        return [pair[1] for pair in self.__path]

    @property
    def length(self):
        """The length of the optical path.

        :getter: Returns the total traversed length of the optical path [in metres].
        """
        l = 0.0
        for _, to_comp in self.__path:
            if isinstance(to_comp, Space):
                l += to_comp.L
        return l
