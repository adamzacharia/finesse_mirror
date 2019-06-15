"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import numpy as np
import re
from collections import OrderedDict, namedtuple
from .CMatrix import KLUMatrix, SubMatrixView
from .components import FrequencyGenerator
from .components.node import NodeType
from .freeze import canFreeze
from .frequency import Frequency, SourceFrequency
from .model import SpatialType
from .utilities import check_name

LOGGER = logging.getLogger(__name__)


class Output:
    """
    This in an object that holds outputs from running a simulation. It is
    essentially a wrapped up Numpy structured array whose named elements are
    the names of outputs in a model.

    Detectors are stored in the array by their name. So you can use:

        output['detector_name']

    or, if the key has an attribute called `name` (as all Finesse.detectors do)
    it will use that, so using:

        output[ifo.detector]

    will return the same values.

    The underlying storage format is a Numpy structured array. You can select
    runs by:

        output[ifo.detector][a:b:c]

    where `a:b:c` is your slice. Or you can select multiple outputs with:

        output[['det1', 'det2']][a:b:c]

    Parameters
    ==========
    model : Model
        Model object to get outputs from
    
    shape : np.array shape
        The shape of the underlying data array. use a single integer for 1D
        outputs, N-dimensional outputs can be specified by using tuples, i.e.
        (10,5,100) for a 3D array with the requested sizes.

    sim : :class:`.Simulation`
        Simulation object to get outputs from

    carrier : :class:`.Simulation`, optional
        Associated carrier simulation if running an audio simulation.
    """

    def __init__(self, model, shape):
        self.__outputs = {}
        self.__num = -1
        self.__model = model
        self.__units  = []
        dtypes = []
        
        for det in self.__model.detectors:
            dtypes.append((det.name, det.dtype))

        self.__dtype = np.dtype(dtypes)
        self.__outputs = np.empty(shape, dtype=self.__dtype)
        self.x = np.empty(shape, dtype=np.float64)
        self.__y = sim.model.yaxis

    def __getattr__(self, key):
        return self[key]

    def __str__(self):
        return str(self.__outputs)

    @property
    def entries(self):
        """
        The number of outputs that have been stored in here so far
        """
        return self.__num + 1

    @property
    def shape(self):
        return self.__outputs.shape

    def outputs(self):
        """
        Returns all the outputs that have been stored.
        """
        return self._Output__outputs.dtype.names

    def expand(self, shape):
        """
        Expands the output buffer by `shape` elements. This will be slow if you
        call repeatedly to increase by just a few elements as the whole array
        is copied into a new block of memory.

        Parameters
        ==========
        shape
            Shape of new array to make
        """
        self.__outputs = np.append(self.__outputs, np.empty(shape, dtype=self.__dtype))

    def __getitem__(self, key):
        if hasattr(key, 'name'):
            return self.__outputs[key.name]
        else:
            return self.__outputs[key]

    def update(self, index):
        """
        Calling this will add an entry to the outputs stored. Calling it
        multiple times without re-running the simulation will result in
        duplicate entries.

        Parameters
        ==========
        index
           Index to calculate outputs for, use tuples of N-size for
           N-dimensional outputs

        """
        self.__num += 1

        for det in self.__sim.model.detectors:
            self.__outputs[det.name][index] = det.get_output(self.__sim, self.__carrier)

    def plot(self, detectors=None, yscale=None, yaxis=None):
        """
        Plot the results from all outputs on a graph.

        Parameters
        ==========
        detectors : list of str or list of :class:`.Detector`, optional
            List of detectors to plot output from, defaults to all detectors.

        yscale : str, optional
            yaxis scale, either 'lin' or 'log'. Defaults to value of `yaxis`
            command, or 'lin'.

        yaxis : str, optional
            yaxes to plot. One of [abs, deg, re, im, db], or any two separated
            by ':'.
            Defaults to value of `yaxis` command, or 'abs'.
        """
        import matplotlib.pyplot as plt

        def get_func(s):
            if s == "abs":
                func = np.abs
                label = "Absolute [au]"
            elif s == "deg":
                def func(x): return np.angle(x, deg=True)
                label = "Phase [deg]"
            elif s == "db":
                def func(x): return 10 * np.log10(np.abs(x))
                label = "Absolute [db]"
            elif s == "re":
                func = np.real
                label = "Real part [au]"
            elif s == "im":
                func = np.imag
                label = "Imaginary part [au]"
            else:
                LOGGER.error(f"Unknown yaxis type '{s}'")
                def func(x): return x
            return func, label

        if detectors is None:
            detectors = self.outputs()
        if yscale is None:
            if self.__y is None:
                yscale = "lin"
            else:
                yscale = self.__y["scale"]
        if yaxis is None:
            if self.__y is None:
                yaxis = "abs"
            else:
                yaxis = self.__y["axes"]

        if yscale == "log":
            def plot_cmd(ax, *args, **kwargs): ax.semilogy(*args, **kwargs)
        elif yscale == "lin":
            def plot_cmd(ax, *args, **kwargs): ax.plot(*args, **kwargs)
        else:
            LOGGER.error(f"Unknown yaxis scale {yscale}")
            return

        fig = plt.figure()

        if ":" in yaxis:
            ax1 = fig.add_subplot(2, 1, 1)
            ax2 = fig.add_subplot(2, 1, 2, sharex=ax1)

            axes = yaxis.split(":")
            func1, label1 = get_func(axes[0])
            func2, label2 = get_func(axes[1])

            ax1.set_ylabel(label1)
            ax2.set_ylabel(label2)

            def plot(det, *args, **kwargs):
                plot_cmd(ax1, self.x, func1(det), *args, **kwargs)
                plot_cmd(ax2, self.x, func2(det), *args, **kwargs)

            def legend():
                ax1.legend()
                ax2.legend()
        else:
            ax1 = fig.add_subplot(1, 1, 1)
            func, label = get_func(yaxis)
            ax1.set_ylabel(label)

            def plot(det, *args, **kwargs):
                plot_cmd(ax1, self.x, func(det), *args, **kwargs)

            def legend():
                ax1.legend()

        for out in detectors:
            plot(self[out], label=out)
        legend()
        plt.show()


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
        import networkx as nx
        self.__nx = nx
        self.__model       = model
        self.__name        = check_name(name)
        self.__M           = None
        self.__Mq          = None
        self._to_update    = []
        self.__audio_freq  = bool(is_audio)
        # register that this simulation is dependant on this model
        model._register_simulation(self)

    @property
    def is_audio(self): return self.__audio_freq

    # TODO: decide whether we want this - not strictly necessary as this can
    #       be determined via the model anyway, but all _fill_matrix and _on_build
    #       methods seem to reference attributes via the Simulation rather than
    #       the Model right now so this is for convenience
    @property
    def is_modal(self): return self.model.spatial_type == SpatialType.MODAL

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
    def frequencies(self):
        """The :class:`.Frequency` objects present in this simulation.

        :getter: Returns a list of the simulation's frequencies (read-only).
        """
        return self.__frequencies

    @property
    def source_frequencies(self):
        """The :class:`.SourceFrequency` objects that each component
        depends on.

        :getter: Returns a :class:`dict`, with
                 :class:`.SourceFrequency` as the key, and
                 :class:`set` of components as the value.
        """
        return self.__source_frequencies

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
    def Mq(self):
        """
        A reference to the underlying quantum Matrix object.

        :getter: Returns a reference to the quantum matrix (read-only).
        """
        return self.__Mq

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
        return len(self.network.nodes) * len(self.__frequencies) * self.__HOMS.shape[0]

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
        return self.__node_info[node].index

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
        assert(freq < self.__node_info[node].nfreqs) # Requested frequency not available for this node
        return self.__node_info[node].freq_index + freq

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
        Nf = self.__node_info[node].nfreqs
        Nh = self.__node_info[node].nhoms
        assert(freq < Nf) # Requested frequency not available for this node
        assert(hom < Nh)  # Requested hom not available for this node
        return self.__node_info[node].rhs_index + freq * Nh + hom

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

    def fill(self, fill_all=True, carrier=None):
        if fill_all:
            todo = self.__edge_owners
        else:
            todo = self._to_update
        for owner in todo:
            owner._fill_matrix(self, carrier=carrier)

    def fill_rhs(self, carrier=None):
        for fn in self.__fill_rhs:
            fn(self, carrier)

    def fill_qnoise_rhs(self):
        if self.is_modal:
            Nhom = self.__HOMS.shape[0]
        else:
            Nhom = 1
        for comp in self.__components:
            # Fill in all open port vacuum contributions
            for port in comp.ports:
                if port.type != NodeType.OPTICAL or port.is_connected:
                    continue
                for freq in self.frequencies:
                    for hom in range(Nhom):
                        idx = self.field(port.i, freq.index, hom)
                        self.__Mq[idx] = self.model._UNIT_VACUUM / 2 * (1 + freq.carrier.f / self.model.f0)
            # Then ask components for their noise contributions
            if hasattr(comp, "_fill_qnoise_rhs"):
                comp._fill_qnoise_rhs(self)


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
        self.__qsubmatrices = OrderedDict()
        self.__node_info   = OrderedDict()

        NodeInfoEntry = namedtuple("NodeInfoEntry", "index rhs_index freq_index nfreqs nhoms")

        # TODO: (sjr) where should beam tracing be called? Here seems most sensible
        #       place as _on_build methods may require use of beam params, but
        #       need a way to pass args to beam_trace call => some beam_trace_args
        #       field of Model perhaps
        if self.is_modal: self.model.beam_trace()

        if not self.is_audio:
            # For now we just get all the optical nodes to simulate in the DC matrix
            self.__nodes = self.model.optical_network.nodes
        else:
            # For audio matrix we solve all types
            self.__nodes = self.model.network.nodes

        # Make sure we have all the right frequencies before we build
        # everything
        # TODO: This should be here but it creates new frequency objects and
        # replaces those before it even though it's the "same" frequency bin.
        # self.model.update_frequencies()

        # If making an audio matrix we make the upper and lower
        # around each of the frequencies in the model
        if not self.is_audio:
            self.__frequencies = self.model.frequencies
            self.__source_frequencies = self.model.source_frequencies
        else:
            self.__frequencies = []
            audio = SourceFrequency("audio", self.model.fsig.f)
            self.__source_frequencies = self.model.source_frequencies
            self.__source_frequencies[audio] = set()

            N = 0
            for freq in self.model.frequencies:
                upper = freq + Frequency.from_source(audio)
                upper.order = +1
                upper.carrier = freq
                lower = freq - Frequency.from_source(audio)
                lower.order = -1
                lower.carrier = freq
                upper.index = N
                lower.index = N + 1
                self.__frequencies.append(upper)
                self.__frequencies.append(lower)
                N += 2

        Nf   = len(self.__frequencies)
        if self.is_modal:
            Nhom = self.__HOMs.shape[0]
        else:
            Nhom = 1

        assert(Nhom > 0)
        assert(Nf > 0)

        s_rhs_idx = 0
        s_f_idx = 0

        for i, n in enumerate(self.nodes):
            # Optical nodes have HOM information, mech/elec don't, all have frequencies though
            if n.type is NodeType.OPTICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self.__node_info[n] = NodeInfoEntry(i, s_rhs_idx, s_f_idx, Nf, Nhom)
                # Add in the diagonal elements of the matrix
                for freq in range(Nf):
                    self.M().add_diagonal_elements(Nhom, self.findex(n, freq), u"I")

                s_rhs_idx += Nf * Nhom
                s_f_idx   += Nf * Nhom

            elif n.type is NodeType.MECHANICAL or n.type is NodeType.ELECTRICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self.__node_info[n] = NodeInfoEntry(i, s_rhs_idx, s_f_idx, 1, 1)
                # Should mechanical motions have multiple frequencies?
                self.M().add_diagonal_elements(1, self.findex(n, 0), u"I")
                s_rhs_idx += 1
                s_f_idx   += 1
            else:
                raise Exception("Not handled")

        _done = {}

        # Store all the edge owners we'll need to loop over and call fill on
        self.__edge_owners = []
        # use set for unique edges
        for el in set(self.__nx.get_edge_attributes(self.model.network, "owner").values()):
            self.__edge_owners.append(el())

        # Store all the elements that might fill the RHS
        self.__fill_rhs = []

        for el in self.__components:
            if hasattr(el, "_fill_rhs"):
                self.__fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_on_build"):
                el._on_build(self)

        # Loop over every edge in the network which represents a bunch of
        # connections between frequencies and HOMs between two nodes
        for owner in self.__edge_owners:
            if owner in _done:
                continue

            couples_f = isinstance(owner, FrequencyGenerator)

            # For each connection this element wants...
            for name in owner._registered_connections:
                nio = owner._registered_connections[name]  # (input, output)
                # If we are a carrier matrix only compute optics, no AC
                if not self.is_audio:
                    if (nio[0].type is not NodeType.OPTICAL or nio[1].type is not NodeType.OPTICAL):
                        continue

                # Loop over all the frequencies we can couple between and add
                # submatrixes to the overall model
                for i, ifreq in enumerate(self.frequencies):
                    for j, ofreq in enumerate(self.frequencies):
                        #for k in range(Nhom):
                        # For each input and output frequency check if our
                        # element wants to couple them at this
                        if couples_f and not owner._couples_frequency(name, ifreq, ofreq):
                            continue
                        elif not couples_f and ifreq != ofreq:
                            # If it doesn't couple frequencies and the
                            # frequencies are different then ignore
                            continue

                        iodx = []  # submatrix indices
                        tags = []  # descriptive naming tags for submatrix key
                        key_name = re.sub(r"^[^.]*\.", "", name)
                        key_name = re.sub(r">[^.]*\.", ">", key_name)
                        key  = [owner, key_name]

                        # Get simulation unique indices for submatrix
                        # position. How we get these depends on the type of
                        # the nodes involved
                        for freq, node in zip((ifreq, ofreq), nio):
                            if node.type is NodeType.OPTICAL:
                                iodx.append(self.findex(node, freq.index))
                                tags.append(freq.name)
                                key.append(freq)
                            else:
                                # Mechanical and electrical don't have multiple
                                # freqs, so always use the zeroth frequency index
                                iodx.append(self.findex(node, 0))
                                tags.append('audio')
                                key.append(None)

                        assert(len(iodx) == 2)
                        assert(len(key) == 4)

                        if tuple(key) not in self.__submatrices:
                            smname = "{}__{}__{}".format(name, *tags)

                            #print(*iodx, self.name, smname, i, j)
                            # Then we get a view of the underlying matrix which
                            # we set the values with.
                            # Store one for each frequency
                            self.__submatrices[tuple(key)] = SubMatrixView(self.M(), *iodx, smname)
                        else:
                            # Check if we've just requested the same submatrix.
                            sm = self.__submatrices[tuple(key)]
                            if sm.from_idx != iodx[0] or sm.to_idx != iodx[1]:
                                raise Exception("Requested submatrix has already been requested,"
                                                "but new one has different indices")
                            else:
                                continue

            _done[owner] = True

        self.__M.construct()
        self.__M.factor()

        if self.is_audio:
            self.__Mq = np.zeros(self.__M.num_equations)

        return self

    def __exit__(self, type_, value, traceback):
        self.__M           = None
        self.__Mq          = None
        self.__submatrices = None
        
    def active(self):
        return self.__M is not None

    def print_matrix(self):
        self.__M.print_matrix()

    def solve(self):
        if not self.__nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        self.out = -1 * self.M().solve()

    def __get_component(self, name):
        """Get a component in the simulation by name.

        Parameters
        ----------
        name : str
            The name of the component to get

        Returns
        -------
        obj : Sub-class of :class:`.ModelElement`
            The requested component
        """
        for c in self.__edge_owners:
            if c.name == name:
                return c
        raise ValueError(f"Component {name} not found in simulation.")

    def __update_puts(self):
        """Recalculate all `put` commands."""
        for put in self.model.puts:
            comp = put[0]
            if isinstance(comp, str):
                comp = self.__get_component(comp)
            # TODO: correct value handling, need to be able to get references
            # to component attributes, variables etc.
            value = int(put[2])
            setattr(comp, put[1], value)

    def update_source_frequency(self, name, f):
        """Update a :class:`.SourceFrequency`'s frequency.

        Parameters
        ----------
        name : str
            The name of the :class:`.SourceFrequency` to update.
        f : float
            The new frequency value to set.
        """
        for freq, comp_list in self.__source_frequencies.items():
            if freq.name == name:
                freq.f = f
                for comp in comp_list:
                    comp._update_source_frequency(self, freq)

        # TODO: This should really be more efficient

    def run(self, carriers=None, zero_rhs=True, fill_rhs=True, fill_matrix=True):
        """Executes the simulation for model in its current state.

        Takes the following steps to compute an output:
         * Clears the RHS vector (if zero_rhs = True)
         * Fills the matrix (if keep_matrix = True)
         * Fills the RHS vector (if fill_rhs = True)
         * Solves
         * Fills the detector output list

        Results are saved in `Simulation.out` property.

        Parameters
        ----------
        carriers : :class:`Simulation`
            If running an audio sideband simulation then the carrier fields
            simulation object must be supplied.

        Returns
        -------
        out : :class:`numpy.ndarray`
            The solved RHS vector.
        """
        if not self.__nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        if self.model.xaxis is None:
            xaxis = None
            out = Output(1, self, carriers)
        else:
            xaxis = self.model.xaxis
            start = xaxis["min"]
            stop = xaxis["max"]
            steps = xaxis["steps"]
            out = Output(steps + 1, self, carriers)
            if xaxis["scale"] == "lin":
                out.x[:] = np.linspace(start, stop, steps + 1)
            elif xaxis["scale"] == "log":
                out.x[:] = np.logspace(np.log10(start), np.log10(stop), steps + 1)
            xaxis["component"] = [(self.__get_component(xaxis["component"]), 1)]

        for put in self.model.puts:
            comp = put[0]
            if isinstance(comp, str):
                comp = self.__get_component(comp)
            # TODO: correct value handling, need to be able to get references
            # to component attributes, variables etc.
            if put[2] == "$x1":
                xaxis["component"].append((comp, 1))
            elif put[2] == "$mx1":
                xaxis["component"].append((comp, -1))
            else:
                value = int(put[2])
                setattr(comp, put[1], value)

        if fill_matrix:
            self.fill(fill_all=True, carrier=carriers)
        if zero_rhs:
            self.M().clear_rhs()
        if fill_rhs:
            self.fill_rhs(carriers)

        if xaxis is not None:
            for comp, sign in xaxis["component"]:
                self._to_update.append(comp)

        for i, point in enumerate(out.x):
            if xaxis is not None:
                for comp, sign in xaxis["component"]:
                    setattr(comp, xaxis["parameter"], sign * point)

            # retrace only if model is modal and a parameter has
            # changed which would require a retrace (i.e. space
            # lengths, surface radii of curvature, lens focal lengths)
            if self.is_modal and self.model._retrace_required:
                self.model.beam_trace()
                self.model._retrace_required = False

            if fill_matrix:
                self.fill(fill_all=False, carrier=carriers)
            if zero_rhs:
                self.M().clear_rhs()
            if fill_rhs:
                self.fill_rhs(carriers)

            self.M().refactor()

            # -1 here because we compute the negative of the interferometer
            # matrix. Why? Because the -1 sign only gets applied once along the
            # diagonal rather than for every non-diagonal element. Which means
            # equations are written as they are in math.
            self.out = -1*self.M().solve()

            if self.is_audio:
                self.fill_qnoise_rhs()

            out.update(i)

        return self.out

    def __copy__(self):
        raise Exception("Simulation objects can not be copied")

    def __deepcopy__(self, memo):
        raise Exception("Simulation objects can not be deepcopied")
