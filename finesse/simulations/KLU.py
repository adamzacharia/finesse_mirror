"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import weakref
import numpy as np
import re
import networkx as nx
import sys
import gc

from finesse.cmatrix import _Column, _SubMatrix
from numpy.lib.stride_tricks import as_strided

from collections import OrderedDict, namedtuple
from finesse.cmatrix import KLUMatrix
from finesse.components import FrequencyGenerator, Space
from finesse.components.node import NodeType
from finesse.freeze import canFreeze
from finesse.frequency import Frequency, generate_frequency_list
from finesse.enums import SpatialType
from finesse.utilities import check_name
from finesse.element import Symbol
from finesse.analysis import Output
from copy import deepcopy
from .base import BaseSimulation

LOGGER = logging.getLogger(__name__)


class KLUSimulation(BaseSimulation):
    def active(self):
        return self._M is not None

    def print_matrix(self):
        self._M.print_matrix()

    def _clear_rhs(self):
        return self.M().clear_rhs()

    def set_source(self, field_idx, vector):
        self.M().set_rhs(self.field(*field_idx), vector)
        return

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
        self.out = -1*self._M.solve()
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

    def __enter__(self):
        """
        When entered the Simulation object will create the matrix to be used in
        the simulation.

        This is where the matrix gets allocated and constructed. It will expect
        that the model structure does not change after this until it has been
        exited.
        """
        # Set the matrix method we'll be using to run this simulation
        self._M = KLUMatrix(self.name)
        # Initialising the simulation expects there to be a self._M class that handles the
        # matrix build/memory/etc. This must be set before initialising.

        self._initialise()

        self._M.construct()
        self._fill(carriers = np.zeros((self._M.num_equations,)))
        #self.print_matrix()
        self._M.factor()

        # TODO ddb: this should be chcking audio and that we have quantum calculations going on
        # TODO ddb: create sparse noise source matrix
        # TODO ddb: noise calculations probably more generic than just quantum
        if self.is_audio:
            self._Mq = np.zeros(self._M.num_equations)

        return self

    def __exit__(self, type_, value, traceback):
        self._unbuild()

        _ref = self._M

        self._M           = None
        self._Mq          = None
        self._submatrices = None

        refs = gc.get_referrers(_ref)
        Nref = len(refs)

        if Nref > 0:
            LOGGER.warn(f"Something other than the Simulation object (N={Nref}) is keeping"
                        f" a reference to the matrix object {repr(self._M)}."
                        " Could lead to excessive memory usage if not released.")
            for _ in refs:
                LOGGER.warn(f" - {repr(_)}")

        del _ref

    def _initialise_submatrices(self):
        # Add in the diagonal elements of the matrix
        for n, node_inf in self._node_info.items():
            Nsm = node_inf.nfreqs
            Neq = node_inf.nhoms
            for freq in range(Nsm):
                fidx = self.findex(n, freq)  # Get index for this submatrix
                self.M().add_diagonal_elements(Neq, fidx, f"I,node={n.full_name},f={freq},fidx={fidx},Neq={Neq}")

        _done = {}
        # Loop over every edge in the network which represents a bunch of
        # connections between frequencies and HOMs between two nodes
        for owner in self._edge_owners:
            if owner in _done:
                continue

            couples_f = isinstance(owner, FrequencyGenerator)

            # For each connection this element wants...
            for name in owner._registered_connections:
                # convert weak ref (input, output)
                nio = tuple((owner.nodes[_] for _ in owner._registered_connections[name]))

                # If we are a carrier matrix only compute optics, no AC electronics or mechanics
                if not self.is_audio:
                    if (nio[0].type is not NodeType.OPTICAL or nio[1].type is not NodeType.OPTICAL):
                        continue

                # Loop over all the frequencies we can couple between and add
                # submatrixes to the overall model
                for i, ifreq in enumerate(self.frequencies):
                    for j, ofreq in enumerate(self.frequencies):
                        # For each input and output frequency check if our
                        # element wants to couple them at this
                        if couples_f and not owner._couples_frequency(self, name, ifreq, ofreq):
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

                        if tuple(key) not in self._submatrices:
                            smname = "{}__{}__{}".format(name, *tags)

                            #print("Requesting:", *iodx, self.name, smname, i, j, nio)
                            # Then we get a view of the underlying matrix which we set the values with.
                            # Store one for each frequency. By requesting this view we are telling
                            # the matrix that these elements should be non-zero in the model

                            #TODO, there should be a better registry for diagonals
                            #support
                            if isinstance(owner, Space):
                                self._submatrices[tuple(key)] = self._M.get_sub_diagonal_view(*iodx, smname)
                            else:
                                self._submatrices[tuple(key)] = self._M.get_sub_matrix_view(*iodx, smname)
                        else:
                            # Check if we've just requested the same submatrix.
                            sm = self._submatrices[tuple(key)]
                            if sm.from_idx != iodx[0] or sm.to_idx != iodx[1]:
                                raise Exception("Requested submatrix has already been requested,"
                                                "but new one has different indices")
                            else:
                                continue

            _done[owner] = True

