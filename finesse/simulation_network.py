"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import numpy as np
import re
import networkx as nx

from collections import OrderedDict, namedtuple, defaultdict
from finesse.components import FrequencyGenerator
from finesse.components.node import NodeType
from finesse.freeze import canFreeze
from finesse.frequency import Frequency, generate_frequency_list
from finesse.model import SpatialType
from finesse.utilities import check_name
from finesse.element import Symbol
from copy import deepcopy
from . import simulation

from .matrix import SRE_copy, SREdense_numeric_inverse, SREDenseInverter

LOGGER = logging.getLogger(__name__)


#@canFreeze
class DigraphSimulationBase(simulation.Simulation):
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
    def set_source(self, field_idx, vector):
        if len(field_idx) == 3:
            node, freq_idx, subidx = field_idx
        elif len(field_idx) == 2:
            node, freq_idx = field_idx
            subidx = None

        freq = self._frequencies[freq_idx]
        Mnode = (node, freq)

        if subidx is None:
            assert(vector.shape == (self._M_sizes[Mnode],))
            self._M_sources[Mnode] = vector
        else:
            try:
                source_vect = self._M_sources[Mnode]
            except KeyError:
                source_vect = np.zeros((self._M_sizes[Mnode],), dtype = complex)
                self._M_sources[Mnode] = source_vect
            source_vect[subidx] = vector
        return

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
        iodx_semantic = self._submatrix_semantic_map[key]
        Mnode_fr, Mnode_to = iodx_semantic
        if Mnode_to in self._M_seq[Mnode_fr]:
            return self._M_edges[Mnode_fr, Mnode_to]
        else:
            self._M_seq[Mnode_fr].add(Mnode_to)
            self._M_req[Mnode_to].add(Mnode_fr)
            shape = (self._M_sizes[Mnode_to], self._M_sizes[Mnode_fr])
            matrix = np.empty(shape, dtype = complex)
            self._M_edges[Mnode_fr, Mnode_to] = matrix
            #assumes that the getter will be filling this matrix
            return matrix

    def __enter__(self):
        """
        When entered the Simulation object will create the matrix to be used in
        the simulation.

        This is where the matrix gets allocated and constructed. It will expect
        that the model structure does not change after this until it has been
        exited.
        """
        self._M_sources = dict()
        self._M_sizes   = dict()
        self._M_seq = defaultdict(set)
        self._M_req = defaultdict(set)
        self._M_edges = dict()
        self._HOMs                    = self.model.homs.copy()
        self._components              = self.model.components
        self._detectors               = self.model.detectors
        self._submatrix_semantic_map  = OrderedDict()
        self._qsubmatrix_semantic_map = OrderedDict()
        self._node_info               = OrderedDict()

        NodeInfoEntry = namedtuple("NodeInfoEntry", "index rhs_index freq_index nfreqs nhoms")

        # TODO: (sjr) where should beam tracing be called? Here seems most sensible
        #       place as _on_build methods may require use of beam params, but
        #       need a way to pass args to beam_trace call => some beam_trace_args
        #       field of Model perhaps
        if self.is_modal:
            self.model.beam_trace()

        network = self.model.network

        if not self.is_audio:
            LOGGER.info("Building DC simulation")
            # For now we just get all the optical nodes to simulate in the DC matrix
            # convert from weakrefs
            self._nodes = {
                n : network.nodes[n]['weakref']()
                for n in network.nodes
                if 'optical' in network.nodes[n]
            }
        else:
            LOGGER.info("Building AC simulation")
            # For audio matrix we solve all types
            self._nodes = {
                n: network.nodes[n]['weakref']()
                for n in network.nodes
            }

        # If no frequencies were specified then generate a default set
        if self._input_frequencies is None:
            self._input_frequencies = generate_frequency_list(self.model)

        self._frequencies = []

        LOGGER.info('Generating simulation with carrier frequencies %s', self._input_frequencies)
        # Now loop over the requested frequencies for this simulation
        # and generate the frequency bin objects
        if not self.is_audio:
            for i, f in enumerate(self._input_frequencies):
                self._frequencies.append(
                    Frequency(
                        str(f.eval(keep_changing_symbols=True)),
                        self,
                        f,
                        index=i)
                )
        else:
            for i, f in enumerate(self._input_frequencies):
                fp = f + self.model.fsig.ref
                fm = f - self.model.fsig.ref
                self._frequencies.append(
                    Frequency(
                        str(fp.eval(keep_changing_symbols=True)),
                        self,
                        fp,
                        index=2*i,
                        audio_order=1,
                        audio=True,
                        audio_carrier_index=i
                    ))
                self._frequencies.append(
                    Frequency(
                        str(fm.eval(keep_changing_symbols=True)),
                        self,
                        fm,
                        index=2*i+1,
                        audio_order=-1,
                        audio=True,
                        audio_carrier_index=i)
                )

        Nf = len(self._frequencies)

        if self.is_modal:
            Nhom = self._HOMs.shape[0]
        else:
            Nhom = 1

        assert(Nhom > 0)
        assert(Nf > 0)

        s_rhs_idx = 0
        s_f_idx = 0

        for i, n in enumerate(self.nodes.values()):
            # Optical nodes have HOM information, mech/elec don't, all have frequencies though
            if n.type is NodeType.OPTICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self._node_info[n] = NodeInfoEntry(i, s_rhs_idx, s_f_idx, Nf, Nhom)
                # Add in the diagonal elements of the matrix
                for freq in self._frequencies:
                    Mnode_key = (n, freq)
                    self._M_seq[Mnode_key].add(Mnode_key)
                    self._M_req[Mnode_key].add(Mnode_key)
                    #self._M_edges[Mnode_key, Mnode_key] = np.eye(Nhom)
                    #use scalar types for diagonal arrays
                    self._M_edges[Mnode_key, Mnode_key] = 1
                    self._M_sizes[Mnode_key] = Nhom

                s_rhs_idx += Nf * Nhom
                s_f_idx   += Nf * Nhom

            elif n.type is NodeType.MECHANICAL or n.type is NodeType.ELECTRICAL:
                #(index, RHS index, frequency index, num freqs, num HOM)
                self._node_info[n] = NodeInfoEntry(i, s_rhs_idx, s_f_idx, 1, 1)
                # Should mechanical motions have multiple frequencies?
                Mnode_key = (n, 0)
                self._M_seq[Mnode_key].add(Mnode_key)
                self._M_req[Mnode_key].add(Mnode_key)
                self._M_edges[Mnode_key, Mnode_key] = np.eye(1)
                self._M_sizes[Mnode_key] = 1
                s_rhs_idx += 1
                s_f_idx   += 1
            else:
                raise Exception("Not handled")

        _done = {}

        # Store all the edge owners we'll need to loop over and call fill on
        self._edge_owners = []
        # use set for unique edges
        for el in set(nx.get_edge_attributes(self.model.network, "owner").values()):
            self._edge_owners.append(el())

        # Store all the elements that might fill the RHS
        self._fill_rhs = []
        self._compute_knm_matrices = []

        # Get any callbacks for the elements in the model
        # tell the element that we have now built the model and it
        # should do some initialisations for running simulations
        for el in self.model.elements.values():
            if hasattr(el, "_fill_rhs"):
                self._fill_rhs.append(el._fill_rhs)

            if hasattr(el, "_compute_knm_matrices"):
                self._compute_knm_matrices.append(el._compute_knm_matrices)

            if hasattr(el, "_on_build"):
                el._on_build(self)

        # Loop over every edge in the network which represents a bunch of
        # connections between frequencies and HOMs between two nodes
        for owner in self._edge_owners:
            if owner in _done:
                continue

            couples_f = isinstance(owner, FrequencyGenerator)

            # For each connection this element wants...
            for name in owner._registered_connections:
                nio = tuple((owner.nodes[_] for _ in owner._registered_connections[name]))  # convert weak ref (input, output)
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
                        if couples_f and not owner._couples_frequency(self, name, ifreq, ofreq):
                            continue
                        elif not couples_f and ifreq != ofreq:
                            # If it doesn't couple frequencies and the
                            # frequencies are different then ignore
                            continue

                        iodx_semantic = []  # submatrix indices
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
                                iodx_semantic.append((node, freq))
                                iodx.append(self.findex(node, freq.index))
                                tags.append(freq.name)
                                key.append(freq)
                            else:
                                # Mechanical and electrical don't have multiple
                                # freqs, so always use the zeroth frequency index
                                iodx_semantic.append((node, self._frequencies[0]))
                                iodx.append(self.findex(node, self._frequencies[0]))
                                tags.append('audio')
                                key.append(None)

                        assert(len(iodx) == 2)
                        assert(len(key) == 4)

                        if tuple(key) not in self._submatrix_semantic_map:
                            smname = "{}__{}__{}".format(name, *tags)

                            #print(*iodx, self.name, smname, i, j)
                            # Then we get a view of the underlying matrix which
                            # we set the values with.
                            # Store one for each frequency
                            #from icecream import ic
                            #ic(iodx_semantic)
                            #ic(key)
                            self._submatrix_semantic_map[tuple(key)] = iodx_semantic

                            #= SubMatrixView(self.M(), *iodx, smname)
                        else:
                            # Check if we've just requested the same submatrix.
                            ## No need to do this with semantic indexes?
                            #sm = self._submatrix_semantic_map[tuple(key)]
                            #if sm.from_idx != iodx[0] or sm.to_idx != iodx[1]:
                            #    raise Exception("Requested submatrix has already been requested,"
                            #                    "but new one has different indices")
                            #else:
                            #    continue
                            pass

            _done[owner] = True

        # TODO ddb: this should be chcking audio and that we have quantum calculations going on
        # TODO ddb: create sparse noise source matrix
        # TODO ddb: noise calculations probably more generic than just quantum
        if self.is_audio:
            self._Mq = np.zeros(self._M.num_equations)

        return self

    def __exit__(self, type_, value, traceback):
        # let elements know that we have now finished this
        # simulation and do any cleanup if they need to
        for el in self.model.elements.values():
            if hasattr(el, "_on_unbuild"):
                el._on_unbuild(self)

        self._M           = None
        self._Mq          = None
        self._submatrix_semantic_map  = None
        self._qsubmatrix_semantic_map = None

    def print_matrix(self):
        self._M.print_matrix()

    _first_solve = True
    def solve(self):
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        SRE = SRE_copy((
            self._M_seq,
            self._M_req,
            self._M_edges,
        ))
        seq, req, edges = SRE

        #create a principle node to propagate the sources from
        Mrhs_prime = 'rhs'
        seq[Mrhs_prime].add(Mrhs_prime)
        req[Mrhs_prime].add(Mrhs_prime)
        edges[Mrhs_prime, Mrhs_prime] = np.eye(1)

        for Mnode_src, src_vec in self._M_sources.items():
            seq[Mrhs_prime].add(Mnode_src)
            req[Mnode_src].add(Mrhs_prime)
            edges[Mrhs_prime, Mnode_src] = src_vec.reshape(-1, 1)

        #if self._first_solve:
        #    from .matrix.SRE_graphs import SRE_graph
        #    SRE_graph('test_network.pdf', SRE)
        #solve into out_semantic, but also create the usual "out" indexed vector 
        #so that output requests elsewhere in the code can work

        SRE_inv = SREdense_numeric_inverse(
            seq,
            req,
            edges,
            inputs = [Mrhs_prime],
            outputs = seq.keys(),
        )
        seq_i, req_i, edges_i = SRE_inv
        out_semantic = dict()
        for Mnode in seq_i[Mrhs_prime]:
            edges_i[Mrhs_prime, Mnode]
            out_semantic[Mnode] = edges_i[Mrhs_prime, Mnode]

        self._first_solve = False
        self.out_semantic = out_semantic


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
        zero_rhs : boolean
            If true the input vector is not zeroed before filling. This is to enable you
            to inject custom intput vectors if desired.
        fill_rhs: boolean
            If True the input vector is filled, if not the current memory state will be used
        fill_matrix: boolean
            If True the matrix will be filled, if not the current memory state will be used
        Returns
        -------
        out : :class:`numpy.ndarray`
            The solved RHS vector.
        """
        if not self.model.is_built:
            raise Exception("Model has not been built")

        if self.is_modal:
            self.model.beam_trace()
            self.compute_knm()


        self._frequency_map = {f.f:f for f in self.frequencies}

        # fill_all True until we get a better method for detecting what stuff is being updated
        if fill_matrix: self.fill(fill_all=True, carrier=carriers)
        if zero_rhs:    self._M_sources.clear()
        if fill_rhs:    self.fill_rhs(carriers)

        # -1 here because we compute the negative of the interferometer
        # matrix. Why? Because the -1 sign only gets applied once along the
        # diagonal rather than for every non-diagonal element. Which means
        # equations are written as they are in math.
        self.solve()

        # TODO ddb: if audio and quantum calcs needed
        if self.is_audio and False:
            self.fill_qnoise_rhs()

        return None #self.out

    def get_DC_out(self, node, freq=0, hom=0):
        Mnode = (node, self._frequencies[freq])
        outvec = self.out_semantic[Mnode]
        return outvec[hom]


class DigraphSimulation(DigraphSimulationBase):
    _first_solve = True
    def solve(self):
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        SRE = SRE_copy((
            self._M_seq,
            self._M_req,
            self._M_edges,
        ))
        seq, req, edges = SRE

        #create a principle node to propagate the sources from
        Mrhs_prime = 'rhs'
        seq[Mrhs_prime].add(Mrhs_prime)
        req[Mrhs_prime].add(Mrhs_prime)
        edges[Mrhs_prime, Mrhs_prime] = np.eye(1)

        for Mnode_src, src_vec in self._M_sources.items():
            seq[Mrhs_prime].add(Mnode_src)
            req[Mnode_src].add(Mrhs_prime)
            edges[Mrhs_prime, Mnode_src] = src_vec.reshape(-1, 1)

        SREinv = SREDenseInverter(
            seq,
            req,
            edges,
            inputs = [Mrhs_prime],
            outputs = seq.keys(),
        )
        if self._first_solve:
            SREinv.plot_graph('test_network_0.pdf')
        #solve into out_semantic, but also create the usual "out" indexed vector 
        #so that output requests elsewhere in the code can work
        N = 0
        while SREinv.simplify_trivial():
            N += 1
            if self._first_solve:
                SREinv.plot_graph('test_network_{}.pdf'.format(N))
        N += 1
        if self._first_solve:
            SREinv.plot_graph('test_network_{}.pdf'.format(N))
        seq_i, req_i, edges_i = SREinv.numeric_finish()
        out_semantic = dict()
        for Mnode in seq_i[Mrhs_prime]:
            edges_i[Mrhs_prime, Mnode]
            out_semantic[Mnode] = edges_i[Mrhs_prime, Mnode]

        self._first_solve = False
        self.out_semantic = out_semantic

