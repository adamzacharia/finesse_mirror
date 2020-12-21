"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import re
import numpy as np
cimport numpy as np
cimport cython

from finesse.cmatrix cimport CCSMatrix, SubCCSView
from finesse.components.general import NoiseType
from finesse.components.node import NodeType
from finesse.simulations.base cimport BaseSimulation, NodeInfoEntry
from finesse.frequency cimport Frequency
from finesse.components.workspace cimport ConnectionSetting
from finesse.cymath cimport complex_t

LOGGER = logging.getLogger(__name__)

cdef class BaseMatrixSimulation(BaseSimulation):
    def active(self):
        return self._M is not None

    def print_matrix(self):
        self._M.print_matrix()

    cdef _clear_rhs(self):
        self._M.clear_rhs()

    def set_source(self, object node, int freq_idx, int hom_idx, complex value, unicode rhs_key=None):
        self._M.set_rhs(self.field_fast(self.node_id(node), freq_idx, hom_idx), value, rhs_key)

    def set_noise_source(self, object noise_type, object node, int freq_idx, int hom_idx, complex value):
        mat = self._noise_submatrices[noise_type][self.findex(node, freq_idx)]
        fill = np.zeros(mat.view.shape[0], dtype=np.complex128)
        # Minus sign as cmatrix auto-negates this, thinking it's off-diagonal
        # TODO: This shouldn't be needed. There's too much massaging of the cmatrix stuff around for
        # non-KLU uses
        fill[hom_idx] = -value
        (<SubCCSView>mat).fill_za(fill)

    cdef void set_source_fast(self, Py_ssize_t node_id, Py_ssize_t freq_idx, Py_ssize_t hom_idx, complex_t value, unicode rhs_key=None):
        self._M.set_rhs(self.field_fast(node_id, freq_idx, hom_idx), value, rhs_key)

    cpdef void set_source_fast_2(self, Py_ssize_t rhs_idx, complex_t value, unicode rhs_key=None):
        self._M.set_rhs(rhs_idx, value, rhs_key)


    @property
    def M(self):
        """
        A weak reference to the underlying Matrix object.

        .. note::

            References to the Matrix should not be kept.

        :getter: Returns a weak reference to the underlying matrix (read-only).
        """
        return weakref.ref(self._M)

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cdef complex_t get_key_out_fast(self, unicode rhs_key, Py_ssize_t node_id, Py_ssize_t freq=0, Py_ssize_t hom=0):
        cdef Py_ssize_t field_idx = self.field_fast(node_id, freq, hom)

        return self._M.rhs_view[self._M.get_rhs_index(rhs_key)][field_idx]

    cdef _initialise_submatrices(self):
        cdef NodeInfoEntry node_inf
        cdef Frequency ifreq, ofreq
        cdef bint couples_f, is_freq_gen

        from finesse.components import FrequencyGenerator
        # Add in the diagonal elements of the matrices
        for n, node_info_idx in self.nodes_idx.items():
            node_inf = self._c_node_info[node_info_idx]
            Nsm = node_inf.nfreqs
            Neq = node_inf.nhoms
            #print("^^^", n,  "Nsm", Nsm, "Neq", Neq)
            for freq in range(Nsm):
                fidx = self.findex(n, freq)  # Get index for this submatrix
                self._M.add_diagonal_elements(
                    Neq, fidx, f"I,node={n},f={freq},fidx={fidx},Neq={Neq}"
                )

        unique_owners = set(self._edge_owners)
        id_owner = -1

        for ws in self.to_initial_fill:
            owner = ws.owner
            id_owner += 1
            ws.owner_id = id_owner # store the owner index

            id_connection = -1
            N_connections = owner._registered_connections
            SMs = []

            # For each connection this element wants...
            for name in owner._registered_connections:
                id_connection += 1

                # convert weak ref (input, output)
                nio = []
                for _ in owner._registered_connections[name]:
                    nio.append(owner.nodes[_])

                nio = tuple(nio)

                # If we are a carrier matrix only compute optics, no AC electronics or mechanics
                if not self.is_audio:
                    if (nio[0].type is not NodeType.OPTICAL
                        or nio[1].type is not NodeType.OPTICAL):
                        continue

                dim = 0 # Dimension of the frequency coupling matrix
                # If we are not using a specialist connections object then
                # we need to add something to the generic Connections
                Nfi = self._c_node_info[self.node_id(nio[0])].nfreqs
                Nfo = self._c_node_info[self.node_id(nio[1])].nfreqs

                #print("!!!", owner, nio, Nfi, Nfo)

                if nio[0].type == NodeType.OPTICAL:
                    ifreqs = self.frequencies
                elif nio[0].type == NodeType.MECHANICAL:
                    ifreqs = self.mechanical_frequencies[nio[0]].frequencies
                elif nio[0].type == NodeType.ELECTRICAL:
                    ifreqs = self.electrical_frequencies[nio[0]].frequencies
                else:
                    raise ValueError()

                if nio[1].type == NodeType.OPTICAL:
                    ofreqs = self.frequencies
                elif nio[1].type == NodeType.MECHANICAL:
                    ofreqs = self.mechanical_frequencies[nio[1]].frequencies
                elif nio[1].type == NodeType.ELECTRICAL:
                    ofreqs = self.electrical_frequencies[nio[1]].frequencies
                else:
                    raise ValueError()

                #print("   in", nio[0], ifreqs, "\n   out", nio[1], ofreqs)

                # Frequency generators might couple fields, they might not.
                # so by default we set them to.
                is_freq_gen = isinstance(owner, FrequencyGenerator)
                # If the node type is different then we also are probably
                # coupling multiple frequencies together. For examaple,
                # Rad pressure, couples all sideband/carrier beats into
                # a single force state
                if hasattr(owner, '_couples_frequency'):
                    does_f_couple = owner._couples_frequency
                else:
                    does_f_couple = None

                couples_f = is_freq_gen or (nio[0].type != nio[1].type) or does_f_couple is not None
                #print(f"   is_freq_gen={is_freq_gen} couples_f={couples_f}")

                if not hasattr(ws.connections, name):
                    if couples_f:
                        setattr(ws.connections, name, np.empty((Nfi, Nfo) , dtype=object))
                        dim = 2
                    else:
                        setattr(ws.connections, name, np.empty(Nfi, dtype=object))
                        dim = 1
                else:
                    # If a specialist object already exists lets probe it's shape
                    # as that will describe what can actually be coupled or not
                    dim = getattr(ws.connections, name).dimensions

                # Loop over all the frequencies we can couple between and add
                # submatrixes to the overall model
                for ifreq in ifreqs:
                    for ofreq in ofreqs:
                        #print("   &&& TRY ", ifreq, ofreq, does_f_couple)
                        # For each input and output frequency check if our
                        # element wants to couple them at this
                        if couples_f and (does_f_couple is not None and not does_f_couple(
                            ws, name, ifreq, ofreq
                        )):
                            continue
                        elif not couples_f and ifreq.index != ofreq.index:
                            # If it doesn't couple frequencies and the
                            # frequencies are different then ignore
                            continue

                        #print("   &&& ACCEPT ", ifreq, ofreq)

                        iodx = []  # submatrix indices
                        tags = []  # descriptive naming tags for submatrix key
                        key_name = re.sub(r"^[^.]*\.", "", name)
                        key_name = re.sub(r">[^.]*\.", ">", key_name)
                        key = [id_owner, id_connection]

                        # Get simulation unique indices for submatrix
                        # position. How we get these depends on the type of
                        # the nodes involved
                        for freq, node in zip((ifreq, ofreq), nio):
                            iodx.append(self.findex(node, freq.index))
                            tags.append(freq.name)
                            key.append(freq.index)

                        assert len(iodx) == 2
                        assert len(key) == 4

                        # Here we determined whether to conjugate fill a submatrix view or not
                        conjugate_fill = False
                        if self.is_audio:
                            if nio[0].type == nio[1].type == NodeType.OPTICAL:
                                # Opt-2-Opt lower sideband is conjugated
                                if ifreq.audio_order < 0 and ofreq.audio_order < 0:
                                    conjugate_fill = True
                            elif nio[0].type == NodeType.OPTICAL and ifreq.audio_order < 0:
                                # Opt-2-? lower sideband is conjugated
                                conjugate_fill = True
                            elif nio[1].type == NodeType.OPTICAL and ofreq.audio_order < 0:
                                # ?-2-Opt lower sideband is conjugated
                                conjugate_fill = True

                        if tuple(key) not in self._submatrices:
                            smname = "{}__{}__{}".format(name, *tags)

                            # print("Requesting:", *iodx, self.name, smname, i, j, nio)
                            # Then we get a view of the underlying matrix which we set the values
                            # with. Store one for each frequency. By requesting this view we are
                            # telling the matrix that these elements should be non-zero in the
                            # model.
                            setting = ws.connection_settings.get(name)
                            if setting is None:
                                # default to using full matrix if nothing set
                                setting = ConnectionSetting.MATRIX
                            if setting == ConnectionSetting.DIAGONAL:
                                SM = self._M.get_sub_diagonal_view(*iodx, smname, conjugate_fill)
                            elif setting == ConnectionSetting.MATRIX:
                                SM = self._M.get_sub_matrix_view(*iodx, smname, conjugate_fill)
                            elif setting == ConnectionSetting.DISABLED:
                                SM = None
                            else:
                                raise Exception(f"Unhandled setting {setting}")

                            if dim == 1:
                                getattr(ws.connections, name)[ifreq.index] = SM
                            elif dim == 2:
                                # print(getattr(ws.connections, name))
                                # print(getattr(ws.connections, name).shape[0])
                                # print(getattr(ws.connections, name).shape[1])
                                # print(ifreq, ofreq)
                                # print(ifreq.index, ofreq.index)
                                getattr(ws.connections, name)[ifreq.index, ofreq.index] = SM
                            else:
                                raise Exception(f"Unhandled dimension size {dim}")

                            setattr(ws.connections, name + "_idx", id_connection)
                            self._submatrices[tuple(key)] = SM
                            SMs.append(SM)
                        else:
                            # Check if we've just requested the same submatrix.
                            sm = self._submatrices[tuple(key)]
                            if sm.from_idx != iodx[0] or sm.to_idx != iodx[1]:
                                raise Exception(
                                    "Requested submatrix has already been requested,"
                                    "but new one has different indices"
                                )
                            else:
                                continue

    cdef _initialise_noise_submatrices(self):
        import itertools
        cdef NodeInfoEntry node_inf
        cdef Frequency ifreq, ofreq

        for noise_type, sources in self.noise_sources.items():
            M = self._noise_matrices[noise_type]
            self._noise_submatrices[noise_type] = {}

            # Add in the diagonal elements of the matrices
            for n, node_info_idx in self.nodes_idx.items():
                node_inf = self._c_node_info[node_info_idx]
                Nsm = node_inf.nfreqs
                Neq = node_inf.nhoms
                for freq in range(Nsm):
                    fidx = self.findex(n, freq)  # Get index for this submatrix
                    mat = M.add_diagonal_elements(
                        Neq, fidx, f"I,node={n},f={freq},fidx={fidx},Neq={Neq}"
                    )
                    self._noise_submatrices[noise_type][fidx] = mat

            for comp, nodes in sources:
                ws = None
                for _ws in self.to_noise_fill:
                    if _ws.owner is comp:
                        ws = _ws
                        break
                if ws is None:
                        raise Exception("Noise source not registered")
                for name, node in nodes:
                    if node.type == NodeType.OPTICAL:
                        freqs = self.frequencies
                    elif node.type == NodeType.MECHANICAL:
                        freqs = self.mechanical_frequencies[node].frequencies
                    elif node.type == NodeType.ELECTRICAL:
                        freqs = self.electrical_frequencies[node].frequencies
                    else:
                        raise ValueError()

                    if hasattr(comp, '_couples_noise'):
                        couples_noise = comp._couples_noise
                    else:
                        couples_noise = None

                    # Loop over all the noise sidebands we can couple between and add
                    # submatrixes to the overall model
                    for ifreq, ofreq in itertools.product(freqs, freqs):
                        if couples_noise is None and ifreq.index != ofreq.index:
                            continue
                        elif not couples_noise(ws, node, noise_type, ifreq, ofreq):
                            continue

                        iodx = []  # submatrix indices
                        tags = []  # descriptive naming tags for submatrix key
                        key = [ws.owner_id, self.node_id(node)]

                        # Get simulation unique indices for submatrix position.
                        for freq in [ifreq, ofreq]:
                            iodx.append(self.findex(node, freq.index))
                            tags.append(freq.name)
                            key.append(freq.index)

                        assert len(iodx) == 2
                        assert len(key) == 4

                        # Here we determined whether to conjugate fill a submatrix view or not
                        conjugate_fill = False
                        if node.type == NodeType.OPTICAL:
                            # Opt-2-Opt lower sideband is conjugated
                            if ifreq.audio_order < 0 and ofreq.audio_order < 0:
                                conjugate_fill = True

                        if tuple(key) not in self._noise_submatrices[noise_type]:
                            smname = "{}__{}__{}".format(name, *tags)

                            if ifreq == ofreq:
                                SM = self._noise_submatrices[noise_type][self.findex(node, ifreq.index)]
                            else:
                                SM = M.get_sub_matrix_view(*iodx, smname, conjugate_fill)
                            getattr(ws.noise_sources, name)[ifreq.index, ofreq.index] = SM

                            self._noise_submatrices[noise_type][tuple(key)] = SM
                        else:
                            # Check if we've just requested the same submatrix.
                            sm = self._noise_submatrices[noise_type][tuple(key)]
                            if sm.from_idx != iodx[0] or sm.to_idx != iodx[1]:
                                raise Exception(
                                    "Requested submatrix has already been requested,"
                                    "but new one has different indices"
                                )
                            else:
                                continue
