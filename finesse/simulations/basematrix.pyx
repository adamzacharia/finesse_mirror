"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import re
import numpy as np
cimport numpy as np

from finesse.cmatrix cimport CCSMatrix
from finesse.components.node import NodeType
from finesse.simulations.base cimport BaseSimulation, NodeInfoEntry
from finesse.frequency cimport Frequency
from finesse.components.matrixfill cimport ConnectorWorkspace, ConnectionSetting
from finesse.cymath cimport complex_t

LOGGER = logging.getLogger(__name__)

cdef class BaseMatrixSimulation(BaseSimulation):
    def active(self):
        return self._M is not None

    def print_matrix(self):
        self._M.print_matrix()

    cdef _clear_rhs(self):
        self._M.clear_rhs()

    def set_source(self, object node, int freq_idx, int hom_idx, complex value):
        self._M.set_rhs(self.field_fast(self.node_id(node), freq_idx, hom_idx), value)

    cdef void set_source_fast(self, Py_ssize_t node_id, Py_ssize_t freq_idx, Py_ssize_t hom_idx, complex_t value):
        self._M.set_rhs(self.field_fast(node_id, freq_idx, hom_idx), value)

    cdef void set_source_fast_2(self, Py_ssize_t rhs_idx, complex_t value):
        self._M.set_rhs(rhs_idx, value)


    @property
    def M(self):
        """
        A weak reference to the underlying Matrix object.

        .. note::

            References to the Matrix should not be kept.

        :getter: Returns a weak reference to the underlying matrix (read-only).
        """
        return weakref.ref(self._M)

    @property
    def Mq(self):
        """
        A reference to the underlying quantum Matrix object.

        :getter: Returns a reference to the quantum matrix (read-only).
        """
        raise NotImplementedError()
        #return self._Mq

    cdef _initialise_submatrices(self):
        cdef NodeInfoEntry node_inf
        cdef Frequency ifreq, ofreq
        cdef bint couples_f, is_freq_gen

        from finesse.components import FrequencyGenerator, Space
        # Add in the diagonal elements of the matrix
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

                #print("!!!", nio, Nfi, Nfo)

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
                couples_f = is_freq_gen or (nio[0].type != nio[1].type)
                #print(f"   is_freq_gen={is_freq_gen} couples_f={couples_f}")
                if hasattr(owner, '_couples_frequency'):
                    does_f_couple = owner._couples_frequency
                else:
                    does_f_couple = None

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
                        elif not couples_f and ifreq.f != ofreq.f:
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
                            if node.type is NodeType.OPTICAL:
                                iodx.append(self.findex(node, freq.index))
                                tags.append(freq.name)
                                key.append(freq.index)
                            elif node.type is NodeType.MECHANICAL:
                                iodx.append(self.findex(node, 0))
                                tags.append("audio")
                                key.append(None)
                            else:
                                # electrical don't have multiple
                                # freqs, so always use the zeroth frequency index
                                iodx.append(self.findex(node, 0))
                                tags.append("audio")
                                key.append(None)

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

                        #print("!!!!", name, ifreq, ofreq, conjugate_fill)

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
