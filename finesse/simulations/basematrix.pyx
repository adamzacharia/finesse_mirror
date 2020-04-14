"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import re
import networkx as nx

from finesse.components.node import NodeType
from finesse.simulations.base cimport BaseSimulation
from finesse.components.matrixfill cimport ElementWorkspace

LOGGER = logging.getLogger(__name__)

cdef class BaseMatrixSimulation(BaseSimulation):
    def active(self):
        return self._M is not None

    def print_matrix(self):
        self._M.print_matrix()

    def _clear_rhs(self):
        return self.M().clear_rhs()

    def set_source(self, object node, int freq_idx, int hom_idx, complex value):
        self.M().set_rhs(self.field_fast(self.node_id(node), freq_idx, hom_idx), value)

    def solve(self):
        if not nx.is_frozen(self.model.network):
            raise Exception("Model has not been built")

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        # -1 here because we compute the negative of the interferometer
        # matrix. Why? Because the -1 sign only gets applied once along the
        # diagonal rather than for every non-diagonal element. Which means
        # equations are written as they are in math.
        self._M.refactor()
        self.out = -1 * self._M.solve()
        return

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
        return self._Mq

    cpdef _initialise_submatrices(self):
        from finesse.components import FrequencyGenerator, Space

        submatrices_to_alloc = []
        self.build_ids = {}

        # Add in the diagonal elements of the matrix
        for n, node_inf in self._node_info.items():
            Nsm = node_inf["nfreqs"]
            Neq = node_inf["nhoms"]
            for freq in range(Nsm):
                fidx = self.findex(n, freq)  # Get index for this submatrix
                self.M().add_diagonal_elements(
                    Neq, fidx, f"I,node={n.full_name},f={freq},fidx={fidx},Neq={Neq}"
                )

        unique_owners = set(self._edge_owners)
        id_owner = 0

        # Loop over every edge in the network which represents a bunch of
        # connections between frequencies and HOMs between two nodes
        for owner in unique_owners:
            ws = self.ws.get(owner)
            if not ws:
                ws = ElementWorkspace()

            ws.owner_id = id_owner # store the owner index
            id_owner += 1

            couples_f = isinstance(owner, FrequencyGenerator)

            # For each connection this element wants...
            for name in owner._registered_connections:
                # convert weak ref (input, output)
                nio = []
                for _ in owner._registered_connections[name]:
                    nio.append(owner.nodes[_])

                nio = tuple(nio)

                # If we are a carrier matrix only compute optics, no AC electronics or mechanics
                if not self.is_audio:
                    if (
                        nio[0].type is not NodeType.OPTICAL
                        or nio[1].type is not NodeType.OPTICAL
                    ):
                        continue

                # Loop over all the frequencies we can couple between and add
                # submatrixes to the overall model
                for ifreq in self.frequencies:
                    for ofreq in self.frequencies:
                        # For each input and output frequency check if our
                        # element wants to couple them at this
                        if couples_f and not owner._couples_frequency(
                            self, name, ifreq, ofreq
                        ):
                            continue
                        elif not couples_f and ifreq != ofreq:
                            # If it doesn't couple frequencies and the
                            # frequencies are different then ignore
                            continue

                        iodx = []  # submatrix indices
                        tags = []  # descriptive naming tags for submatrix key
                        key_name = re.sub(r"^[^.]*\.", "", name)
                        key_name = re.sub(r">[^.]*\.", ">", key_name)
                        key = [owner, key_name]

                        # Get simulation unique indices for submatrix
                        # position. How we get these depends on the type of
                        # the nodes involved
                        for freq, node in zip((ifreq, ofreq), nio):
                            if node.type is NodeType.OPTICAL:
                                iodx.append(self.findex(node, freq.index))
                                tags.append(freq.name)
                                key.append(freq.index)
                            else:
                                # Mechanical and electrical don't have multiple
                                # freqs, so always use the zeroth frequency index
                                iodx.append(self.findex(node, 0))
                                tags.append("audio")
                                key.append(None)

                        assert len(iodx) == 2
                        assert len(key) == 4

                        submatrices_to_alloc.append((iodx, key, owner))

        # Now we have got a list of all the submatrices we'll need we
        # can now go about allocating them.
        # Want to directly index access submatricies via a index
        # submatrices[]
        for iodx, key, owner in submatrices_to_alloc:
            if tuple(key) not in submatrices_to_alloc:
                smname = "{}__{}__{}".format(name, *tags)

                # print("Requesting:", *iodx, self.name, smname, i, j, nio)
                # Then we get a view of the underlying matrix which we set the values
                # with. Store one for each frequency. By requesting this view we are
                # telling the matrix that these elements should be non-zero in the
                # model.
                if isinstance(owner, Space):
                    self._submatrices[tuple(key)] = self._M.get_sub_diagonal_view(
                        *iodx, smname
                    )
                else:
                    self._submatrices[tuple(key)] = self._M.get_sub_matrix_view(
                        *iodx, smname
                    )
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
