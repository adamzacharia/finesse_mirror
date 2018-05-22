"""
Objects defining optical-cavities existing as "node-wrappers"
around components inside a cavity.
"""

from copy import copy
from functools import reduce
import cmath
import numpy as np
import networkx as nx
from finesse import ModelElement
from .space import Space

# TODO: decide whether to store each cavity property as they
# are computed for faster retrieval of these properties - at
# the moment we are just storing the round-trip ABCD matrix but
# we could store everything (e.g. set self.__length when
# self.round_trip_length is first called)
class Cavity(ModelElement):
    """
    A class representing a cavity-type object in an interferometer
    configuration.

    This class stores the shortest path between the start node
    and end node of the cavity and performs operations on it such
    as setting all the node :class:`.BeamParam` instances along the
    path.
    """
    def __init__(self, name, source_node, target_node):
        """
        Parameters
        ----------
        name : str
            Name of newly created `Cavity` instance.

        source_node : :class:`.Node`
            Node that the cavity trace starts from.

        target_node : :class:`.Node`
            Node that the cavity trace ends at, must be associated with
            the same component as `source_node`.
        """
        super().__init__(name)
        if source_node.component != target_node.component:
            raise Exception("Source and target nodes must "
                            "belong to the same component "
                            "in a Cavity instance.")
        self.__source = source_node
        self.__target = target_node
        self.__source_comp = source_node.component
        self.__rt_ABCD = None
        self.__loss = 0.0
        self.__path = None
        if self._model is not None:
            self.__path = nx.shortest_path(
                self._model.network,
                self.__source,
                self.__target
            )

    @property
    def path(self):
        return copy(self.__path)

    @property
    def round_trip_length(self):
        """Returns the round-trip length of the cavity.

        Returns
        -------
        float
            The length of a single round-trip of the cavity.
        """
        full_path = self.full_path_trace()

        rt_L = 0.0
        for from_node, to_comp in full_path:
            if isinstance(to_comp, Space):
                rt_L += to_comp.L
        return rt_L

    @property
    def FSR(self):
        return self._model._CLIGHT/self.round_trip_length

    # TODO: implement method to compute self.__power
    # TODO: compute self.__loss as 1.0 - self.__power

    @property
    def finesse(self):
        _loss = np.sqrt(1.0 - self.__loss)
        return 0.5*np.pi / np.arcsin(0.5*(1.0 - _loss) / np.sqrt(_loss))

    @property
    def FWHM(self):
        return self.FSR/self.finesse

    @property
    def pole(self):
        return 0.5*self.FWHM

    def full_path_trace(self):
        """Retrieves an ordered list of the cavity
        path trace.

        The list returned is formatted as `[(node, comp), ...]`
        where `comp` can be a :class:`.Space` object or any sub-class
        of :class:`.Connector` and `node` (which is of type :class:`.Node`)
        is an input to `comp`.

        Returns
        -------
        list
            Ordered list of the cavity path trace including nodes,
            components and spaces in the path.
        """
        path_with_comps = [
            (node, node.component)
            for node in self.__path
        ]

        full_path = []
        # retrieve ordered list of nodes with components
        # and spaces in the path - formatted as [(node,
        # comp), ...] where comp can be a Space and node
        # is an input to comp
        for node, comp in path_with_comps:
            if node.is_input:
                full_path.append((node, comp))
            else:
                attached_space = node.attached_space()
                full_path.append((node, attached_space))
        return full_path

    @property
    def ABCD(self):
        """Computes and returns the round-trip ABCD matrix
        of the cavity.

        Returns
        -------
        round_trip_ABCD : :class:`np.matrix`
            The round-trip ABCD matrix.
        """
        full_path = self.full_path_trace()

        matrices = []
        for i, (from_node, to_comp) in enumerate(full_path):
            if to_comp == self.__source_comp:
                to_node = full_path[0][0]
            else:
                to_node = full_path[i+1][0]
            matrices.append(to_comp.ABCD(
                from_node,
                to_node
            ))
        self.__rt_ABCD = reduce(np.dot, matrices)
        return copy(self.__rt_ABCD)

    @property
    def eigenmode(self):
        """Computes and returns the eigenmodes of the cavity.

        Returns
        -------
        complex
            The eigenmode of the cavity.
        """
        if self.__rt_ABCD is not None:
            round_trip_Mabcd = self.__rt_ABCD
        else:
            round_trip_Mabcd = self.ABCD

        _C = round_trip_Mabcd[1, 0]
        _D_minus_A = round_trip_Mabcd[1, 1] - round_trip_Mabcd[0, 0]
        _minus_B = -round_trip_Mabcd[0, 1]

        _sqrt_term = cmath.sqrt(_D_minus_A * _D_minus_A - 4 * _C * _minus_B)
        upper = (_D_minus_A + _sqrt_term)/(2*_C)
        lower = (_D_minus_A - _sqrt_term)/(2*_C)
        if np.imag(upper) > 0: return upper
        if np.imag(lower) > 0: return lower
        # TODO: what do if neither soln has Im{} > 0? just return None for now
        return None

    @property
    def stability(self):
        r"""Computes and returns the stability of the cavity given by
        the :math:`g`-factor:

        .. math::
            g = \frac{A + D + 2}{4},

        where :math:`A` and :math:`D` are the relevant entries of the
        cavity round-trip ABCD matrix. The cavity is stable if the
        following condition is satisfied:

        .. math::
            0 \leq g \leq 1.

        Returns
        -------
        float
            The :math:`g`-factor of the cavity definining its stability.
        """
        if self.__rt_ABCD is not None:
            round_trip_Mabcd = self.__rt_ABCD
        else:
            round_trip_Mabcd = self.ABCD
        _A = round_trip_Mabcd[0, 0]
        _D = round_trip_Mabcd[1, 1]
        _m = 0.5*(_A + _D)
        return 0.5*(1 + _m)

    @property
    def is_stable(self):
        """Flag indicating whether the cavity is stable or not.

        Returns
        -------
        bool
            `True` if `0.0 <= self.stability <= 1.0`, `False` otherwise.
        """
        _g = self.stability
        return not (_g < 0.0 or _g > 1.0)

    def update(self):
        self.__path = nx.shortest_path(
            self._model.network,
            self.__source,
            self.__target
        )
