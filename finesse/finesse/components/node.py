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

    def _setup(self, index, Nf, Nhom):
        """
        Sets the properties of this node for referencing
        different fields.
        
        Parameters
        ----------
        index : int
            Unique node index
        Nf : int
            Number of frequencies at this node
        Nhom : int
            Number of higher order modes
        """
        self._index = index
        self._Nf = Nf
        self._Nhom = Nhom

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

    @property
    def index(self):
        """
        Returns model unique index of this node. The index states where in the
        interferometer matrix this node appears.
        """
        return self._index

    def findex(self, freq):
        """
        Returns model unique index for a given frequency at this node
        """
        return self._index * self._Nf + freq

    def field(self, freq, hom=0):
        """
        Returns a unique index of a field at a particular frequency index at this node
        """
        return self._index * (self._Nf * self._Nhom) + freq * self._Nhom + hom
