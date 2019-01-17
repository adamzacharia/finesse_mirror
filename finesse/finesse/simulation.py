"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import weakref
import networkx as nx
from collections import OrderedDict
from .CMatrix import KLUMatrix, SubMatrixView
from .components import FrequencyGenerator
from .components.node import NodeType
from .freeze import canFreeze, Freezable
from .model import Frequency
from .utilities import check_name


@canFreeze
class Simulation(object):
    """
    Simulation class for executing configuration models.

    The `Simulation` class uses the :class:`.Model` to build
    and fill the sparse matrix and is used as a reference for
    detectors to compute outputs to return to the user.

    .. note::
        Instances of this class **cannot** be copied, they are generated
        from and operate on a :class:`.Model` object in a particular
        built state.

    .. note::
        The module :mod:`pickle` **cannot** be used on instances of this class.
    """
    def __init__(self, model, name, is_audio=False):
        self.__model       = model
        self.__name        = check_name(name)
        self.__M           = None
        self._to_update    = []
        self.__audio_freq  = bool(is_audio)

    @property
    def is_audio(self): return self.__audio_freq

    @property
    def model(self):
        """A reference to the underlying :class:`.Model` instance.

        :getter: Returns a reference to the :class:`.Model` instance
                 used by this simulation (read-only).
        """
        return self.__model

    @property
    def nodes(self):
        """The nodes of the underlying model.

        :getter: Returns a list of the simulation's nodes (read-only).
        """
        return self.__nodes

    @property
    def homs(self): return self.__HOMs

    @property
    def frequencies(self): return self.__frequencies

    @property
    def name(self):
        """Name of the simulation.

        :getter: Returns the name of the simulation (read-only).
        """
        return self.__name

    @property
    def M(self):
        """
        A weak reference to the underlying Matrix object.

        .. note::

            References to the Matrix should not be kept.

        :getter: Returns a weak reference to the underlying matrix (read-only).
        """
        return weakref.ref(self.__M)

    @property
    def num_equations(self):
        r"""
        The number of equations the configuration consists of, given by,

        .. math::
            n_{\mathrm{eq}} = n_{\mathrm{nodes}} n_{\mathrm{freq}} n_{\mathrm{HOM}},

        where :math:`n_{\mathrm{nodes}}` is the number of nodes in the network,
        :math:`n_{\mathrm{freq}}` is the number of frequencies and
        :math:`n_{\mathrm{HOM}}` is the number of higher-order modes.

        :getter: Returns the numbers of equations describing the system (read-only).
        """
        return len(self.network.nodes) * len(self.__frequencies) * len(self.__homs)

    def nindex(self, node):
        """
        Returns simulation unique index of this node. The index states where in the
        interferometer matrix this node appears.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.

        Returns
        -------
        index : int
            Index of the `node`.
        """
        return self.__node_info[node][0]

    def findex(self, node, freq):
        """
        Returns simulation unique index for a given frequency at this node.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.
        freq : int
            Frequency index.

        Returns
        -------
        index : int
            Index of the `node` for a given frequency.
        """
        return self.__node_info[node][2] + freq

    def field(self, node, freq=0, hom=0):
        """
        Returns simulation unique index of a field at a particular frequency
        index at this node.

        Parameters
        ----------
        node : :class:`.Node`
            Node object to get the index of.
        freq : int
            Frequency index.
        hom : int, optional
            Higher Order Mode index, defaults to zero.
        """
        Nf = self.__node_info[node][3]
        Nh = self.__node_info[node][4]
        return self.__node_info[node][0] * Nf * Nh + freq * Nh + hom

    def __getitem__(self, key):
        """
        Returns a dictionary of all the submatrices an element has requested
        for different connections it needs. The key is:

            (element, connection_name, ifreq, ofreq)

        element : finesse.component.Connector
            Is the object reference that created the requests
        connection_name : str
            String name given to the connection
        ifreq : finesse.Frequency
            Incoming frequency
        ofreq : finesse.Frequency
            Outgoing frequency

        Returns
        -------
        dict
        """
        return self.__submatrices[key]

    def fill(self, fill_all=True):
        if fill_all:
            todo = self.__edges
        else:
            todo = self._to_update

        for owner in todo:
            owner._fill_matrix(self)

    def fill_rhs(self, carriers=None):
        for fn in self.__fill_rhs:
            fn(self)

    def fsig(self, carriers):
        for comp, fsig in self.model.fsigs.items():
            comp._fsig(self, carriers, *fsig[1:])

    def __enter__(self):
        """
        When entered the Simulation object will create the matrix to be used in
        the simulation.

        This is where the matrix gets allocated and constructed. It will expect
        that the model structure does not change after this until it has been
        exited.
        """
        self.__M           = KLUMatrix(self.name)
        self.__HOMs        = self.model.homs
        self.__components  = self.model.components
        self.__detectors   = self.model.detectors
        self.__submatrices = OrderedDict()
        self.__node_info   = OrderedDict()

        if not self.is_audio:
            # For now we just get all the optical nodes to simulate in the DC matrix
            self.__nodes = nx.get_node_attributes(self.model.network, 'optical').keys()
        else:
            # For audio matrix we solve all types
            self.__nodes = self.model.network.nodes

        # Make sure we have all the right frequencies before we build everything
        # TODO: This should be here but it creates new frequency objects and replaces
        # those before it even though it's the "same" frequency bin.
        # self.model.update_frequencies()

        # If making an audio matrix we make the upper and lower
        # around each of the frequencies in the model
        if not self.is_audio:
            self.__frequencies = self.model.frequencies
        else:
            self.__frequencies = OrderedDict()

            N = 0

            for freq in self.model.frequencies.values():
                upper = Frequency(freq.name+"_u", f=freq.f + self.model.fsig, order=1,  index=N,   carrier=freq)
                lower = Frequency(freq.name+"_l", f=freq.f - self.model.fsig, order=-1, index=N+1, carrier=freq)
                self.__frequencies[upper.name] = upper
                self.__frequencies[lower.name] = lower
                N += 2

        Nf   = len(self.__frequencies)
        Nhom = len(self.__HOMs)

        assert(Nhom > 0)
        assert(Nf > 0)

        s_rhs_idx = 0
        s_f_idx = 0

        for i, n in enumerate(self.nodes):
            # Optical nodes have HOM information, mech/elec don't, all have frequencies though
            if n.type is NodeType.OPTICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self.__node_info[n] = (i, s_rhs_idx, s_f_idx, Nf, Nhom)
                # Add in the diagonal elements of the matrix
                for freq in range(Nf):
                    self.M().add_diagonal_elements(Nhom, self.findex(n, freq), u"I")

                s_rhs_idx += Nf * Nhom
                s_f_idx   += Nf

            elif n.type is NodeType.MECHANICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self.__node_info[n] = (i, s_rhs_idx, s_f_idx, 1, 1)
                # TODO: Should mechanical motions have multiple frequencies?
                for freq in range(Nf):
                    self.M().add_diagonal_elements(1, self.findex(n, freq), u"I")
                s_rhs_idx += 1
                s_f_idx   += 1
            else:
                raise Exception("Not handled")

        _done = {}
        # Store all the edges we'll need to loop over and call fill on
        self.__edges = []
        # use set for unique edges
        for el in set(nx.get_edge_attributes(self.model.network, "owner").values()):
            self.__edges.append(el())

        # Store all the elements that might fill the RHS
        self.__fill_rhs = []

        for el in self.__components:
            if hasattr(el, "_fill_rhs"):
                self.__fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_on_build"):
                el._on_build(self)

        # Loop over every edge in the network which represents a bunch of connections
        # between frequencies and HOMs between two nodes
        for owner in self.__edges:

            if owner not in _done:
                couples_f = isinstance(owner, FrequencyGenerator)

                # For each connection this element wants...
                for name in owner._registered_connections:
                    for i, ifreq in enumerate(self.frequencies.values()):
                        for j, ofreq in enumerate(self.frequencies.values()):
                            # For each input and output frequency check if our element wants to
                            # couple them at this
                            if couples_f and not owner._couples_frequency(name, ifreq, ofreq):
                                continue
                            elif not couples_f and ifreq != ofreq:
                                # If it doesn't couple frequencies and the frequencies are
                                # different then ignore
                                continue

                            nio = owner._registered_connections[name] # (input, output)

                            if nio[0] not in self.nodes or nio[1] not in self.nodes:
                                # Skip nodes not included in current simulation
                                continue

                            # Get simulation unique indices for submatrix position
                            idx = self.findex(nio[0], i)
                            odx = self.findex(nio[1], j)

                            key = (owner, name, ifreq, ofreq)
                            smname = "{}__{}__{}__{}".format(owner.name, name, ifreq.name, ofreq.name)

                            # Then we get a view of the underlying matrix which
                            # we set the values with. Store one for each frequency
                            self.__submatrices[key] = SubMatrixView(self.M(), idx, odx, smname)

                _done[owner] = True

        self.__M.construct()
        self.__M.factor()

        return self

    def __exit__(self, type_, value, traceback):
        self.__M           = None
        self.__submatrices = None

    def print_matrix(self):
        self.__M.print_matrix()

    def solve(self):
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        self.out = self.M().solve()

    def run(self, carriers=None):
        """Executes the simulation.

        Takes the following steps to compute an output:
         * Clears the RHS vector
         * Fills the matrix
         * Fills the RHS vector
         * Solves
         * Fills the detector output list

        Result is saved in `Simulation.out` property.

        Parameters
        ----------
        carriers : :class:`Simulation`
            If running an audio sideband simulation then the carrier fields
            must be supplied.

        Returns
        -------
        out : :class:`numpy.ndarray`
            The solved RHS vector.
        """
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        self.M().clear_rhs()
        self.fill(fill_all=True)
        self.fill_rhs(carriers)
        if (self.is_audio):
            self.fsig(carriers)
        self.M().refactor()

        # -1 here because we compute the negative of the interferometer matrix.
        # Why? Because the -1 sign only gets applied once along the diagonal rather
        # than for every non-diagonal element. Which means equations are written
        # as they are in math.
        self.out = -1*self.M().solve()
        self.detector_out = {}

        for detector in self.__detectors:
            self.detector_out[detector.name] = detector.get_output(self)

        return self.out

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")
