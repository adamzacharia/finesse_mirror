import weakref

from finesse.freeze import canFreeze, Freezable
from finesse.utilities import check_name

class Nodes(Freezable):
    """
    This contains the nodes at a component.
    """
    def __init__(self):
        self.__nodes = {}

    def __contains__(self, key):
        return key in self.__nodes

    def __getitem__(self, key):
        return self.__nodes[key]

    def __setitem__(self, key, value):
        self.__nodes[key] = value
        self._unfreeze()
        setattr(self, key, value)
        self._freeze()

    def __iter__(self):
        return iter(self.__nodes.values())

    def values(self):
        return self.__nodes.values()

class Node(object):
    """
    An object representation of a specific port connection at a component.

    A `Node` represents a connection point of a component and can only
    be owned by a single component instance - with weak references stored
    by the connected components. Nodes also have additional physical
    properties such as the beam parameter (of type :class:`finesse.gaussian.BeamParam`)
    at the nodes' position within the interferometer.
    """
    def __init__(self, component, port, is_input):
        """
        Parameters
        ----------
        component : Sub-class of :class:`finesse.components.general.Connector`
            The component that this node belongs to
        name : str
            Name of this node
        is_input : bool
            True if the field at this node is going into the component
        """
        self.__component = weakref.ref(component)
        self.__port = int(port)
        self.__is_input = is_input
        self.__qx = None
        self.__qy = None

        name = "n%i" % self.port

        if is_input:
            name += 'i'
        else:
            name += 'o'

        self.__name = name

    def __repr__(self):
        return "<Node {}.{}>".format(self.component.name, self.name)

    @property
    def name(self): return self.__name

    @property
    def port(self): return self.__port

    @property
    def _model(self): return self.__component()._model

    @property
    def is_input(self):
        """
        True if the field at this node goes into self.component.
        """
        return self.__is_input

    @property
    def component(self):
        """
        Returns component this node belongs to
        """
        return self.__component()

    @property
    def q(self):
        if self.qx.q == self.qy.q:
            return self.qx
        else:
            return (self.qx, self.qy)

    @q.setter
    def q(self, value):
        self.qx = value
        self.qy = value

    @property
    def qx(self): return self.__qx
    @qx.setter
    def qx(self, value): self.__qx.q = value

    @property
    def qy(self): return self.__qy
    @qy.setter
    def qy(self, value): self.__qy.q = value

    def attached_space(self):
        """Obtains a reference to the Space object attached to this
        node.

        Parameters
        ----------
        model : :class:`finesse.model.Model`
            Model object that this space has been created in.

        Returns
        -------
        space : :class:`finesse.components.space.Space`
            A reference to the Space object attached to this node.
        """
        if self.__is_input:
            edges = self._model.network.in_edges(self)
        else:
            edges = self._model.network.out_edges(self)

        if not edges: return None

        # TODO: find neater implementation - cannot just index edges
        # as it is a EdgeDataView type object
        for edge in edges:
            edge_data = self._model.network.get_edge_data(*edge)

        return edge_data['owner']()
