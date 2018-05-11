import weakref

from finesse import ModelElement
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
        setattr(self, "n" + key, value)
        self._freeze()

    def values(self):
        return self.__nodes.values()

class Node(object):
    def __init__(self, component, name, is_input):
        """
        Parameters
        ----------
        component : finesse.components.Component
            The component that this node belongs to
        name : str
            Name of this node
        is_input : bool
            True if the field at this node is going into the component
        """
        self.__component = weakref.ref(component)
        self.__name = check_name(name)
        self.__is_input = is_input

    def __repr__(self):
        return "<Node {}.{}>".format(self.component.name, self.name)

    @property
    def name(self):
        return self.__name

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

    def attached_space(self, model):
        """Obtains a reference to the Space object attached to this
        node.

        Parameters
        ----------
        model : finesse.model.Model
            Model object that this space has been created in.
        
        Returns
        -------
        finesse.components.space.Space
            A reference to the Space object attached to this node.
        """
        if self.__is_input: edges = model.network.in_edges(self)
        else: edges = model.network.out_edges(self)
        if not len(edges): return None
        # TODO: find neater implementation - cannot just index edges
        # as it is a EdgeDataView type object
        for edge in edges:
            edge_data = model.network.get_edge_data(*edge)
        return edge_data['owner']()
