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
from copy import deepcopy

from .base import BaseSimulation

LOGGER = logging.getLogger(__name__)


class DenseMatrix(object):
    """
    Example
    -------
    Create a matrix with memory views of different submatrices for giving to components:

        > DM = DenseMatrix("abc")
        >
        > DM.add_diagonal_elements(5, 0, 'a')
        > DM.add_diagonal_elements(5, 1, 'b')
        > DM.add_diagonal_elements(5, 2, 'c')
        > DM.add_diagonal_elements(2, 3, 'd')
        >
        > v1 = DM.get_sub_matrix_view(0, 1, 'b')
        > v2 = DM.get_sub_diagonal_view(0, 2, 'b')
        > v3 = DM.get_sub_matrix_view(3, 1, 'b')
        >
        > DM.construct()
        >
        > v1[:] = 1
        > v2[:] = 0.5
        > v3[:] = 0.75
    """
    class SubMatrixView:
        """
        This class represents a sub-matrix view of a CCS sparse matrix. This allows
        code to access and set values without worrying about the underlying
        sparse compression being used. Although so far this is just for CCS
        formats.

        This object will get a view of a n-by-m sub-matrix starting at index (i,j).
        The values of his matrix will be set initially to the coordinates.
        """
        def __init__(self, Matrix, _from, _to, name, mtype):
            self.M      = weakref.ref(Matrix)
            self._from  = _from
            self._to    = _to
            self.type   = mtype
            Matrix.add_submatrix(_from, _to, name, self, mtype)

        @property
        def from_idx(self): return self._from
        @property
        def to_idx(self): return self._to

        @property
        def view(self):
            return self.A

        def _updateview_(self):
            # This object represents a view of a matrix, this actually gets the
            # submatrix itself to use to fill things
            self.A = self.M().get_submatrix(self._from, self._to)

        def __getitem__(self, key):
            return self.A[key]

        def __setitem__(self, key, value):
            self.A[key] = value


    def __init__(self, name):
        self.__name = name
        self.sub_columns = {}
        self.num_eqs     = 0
        self.diag_map    = {} # Maps submatrix index to RHS element index
        self.__callbacks = []

    @property
    def name(self): return self.__name

    def get_sub_matrix_view(self, from_node, to_node, name):
        return DenseMatrix.SubMatrixView(self, from_node, to_node, name, 'm')

    def get_sub_diagonal_view(self, from_node, to_node, name):
        return DenseMatrix.SubMatrixView(self, from_node, to_node, name, 'd')

    def add_diagonal_elements(self, Neqs, index, name):
        """
        Adds a submatrix to the matrix along its diagonal. This defines what equations exist
        in the matrix, the submatrix values cannot be changed after this, they are always `1`
        Before other submatrices can be added to the matrix the diagonal must be specfied and
        how many equations it represents.

        Parameters
        ----------
        Neqs : Py_ssize_t
            Number of equations this submatrix represents
        _index : long
            Subcolumn index
        name : unicode
            Name used to indentify this coupling in the matrix for debugging
        """
        if index in self.sub_columns:
            raise Exception("Diagonal elements already specified at index {}".format(index))

        self.sub_columns[index] = _Column(Neqs, index, name)
        self.sub_columns[index].submatrices.append(_SubMatrix('d', Neqs, Neqs, index, name))
        # Record what RHS index/number of equations this submatrix will start in
        self.diag_map[index] = self.num_eqs
        self.num_eqs += Neqs

    def add_submatrix(self, _from, _to, name, callback=None, type_='m'):
        """
        Adds a submatrix to the matrix. The nomenclature of `_from` and `_to` refer to the variable
        dependency of the equations this submatrix represents, i.e. the equations in submatrix
        `_to` depends on the values in `-from`. Therefore `_from` is the subcolumn index and `_to`
        is the subrow index.

        Parameters
        ----------
        _from : long
            Subcolumn index
        _to : long
            Subcolumn index
        name : unicode
            Name used to indentify this coupling in the matrix for debugging
        callback : function()
            A callback function that will be called once the matrix has been constructed
        type_ : char (optional)
            Either 'm' for a full submatrix or 'd' for a diagonal element only submatrix
        """
        if _from not in self.sub_columns:
            raise Exception("Must add a diagonal submatrix at index {} first for this subcolumn".format(_from))
        if _to   not in self.sub_columns:
            raise Exception("Must add a diagonal submatrix at index {} first for this subcolumn".format(_to))

        _to_size   = self.sub_columns[_to].size
        _from_size = self.sub_columns[_from].size

        self.sub_columns[_from].submatrices.append(_SubMatrix(type_, _from_size, _to_size, _to, name))

        if callback: self.__callbacks.append(callback)

    def construct(self):
        """
        Constructing the matrix involves taking the metadata submatrix positions
        throughout the matrix and allocating the memory and building the various
        CCS matrix structures. After this the matrix can be populated and sovled.
        """
        self.M   = -np.eye(self.num_eqs, dtype=complex)
        self.rhs =  np.zeros((self.num_eqs,1), dtype=complex)

        for cb in self.__callbacks:
            cb._updateview_()

    def get_submatrix(self, _from, _to):
        # _to -> row
        # _from -> column

        # Starting indicies
        sfidx = self.diag_map[_from]
        stidx = self.diag_map[_to]

        sm = [_ for _ in self.sub_columns[_from].submatrices if _.to == _to][0]
        to_size   = sm.rows
        from_size = sm.columns

        # Only returns diagonal elements if needed
        if sm.type == 'm':
            slf = slice(sfidx, sfidx+from_size, 1)
            slt = slice(stidx, stidx+to_size,   1)
            return self.M.view()[slt,slf]

        elif sm.type == 'd':
            assert(to_size == from_size)
            return as_strided(
                        self.M[stidx:, sfidx:],
                        shape=(to_size,),
                        strides=((self.num_eqs+1)*self.M.itemsize,)
            )
        else:
            raise Exception(f'unexpected submatrix type {sm.type}')



    @property
    def num_equations(self):
        return self.num_eqs

    def get_matrix_elements(self):
        raise NotImplementedError()

    def print_matrix(self):
        raise NotImplementedError()

    def print_rhs(self):
        raise NotImplementedError()

    def set_rhs(self, index, value):
        self.rhs[index] = value

    def clear_rhs(self):
        self.rhs[:] = 0

    def solve(self, transpose=False, conjugate=False):
        """
        solve(self, transpose, conjugate)

        Solve the matrix with options for transposing and conjugating.

        If `transpose` is False, solves the linear system :math:`Ax = b` using the
        ``Symbolic`` and ``Numeric`` objects stored by this class.

        Otherwise, solves the linear system :math:`A^T x = b` or :math:`A^H x = b`. The
        `conjugate` option is zero for :math:`A^T x = b` or non-zero for :math:`A^H x = b`.

        Parameters
        ----------
        transpose : bool
            Flag determining whether to solve the transpose of the matrix.

        conjugate : bool
            Flag determining whether to solve :math:`A^T x =b` or :math:`A^H x = b`
            for the transposed linear system.

        Returns
        -------
        out : np.ndarray
            The (negative) solution vector.
        """
        inv = np.linalg.inv(self.M)
        return inv @ self.rhs


class DenseSimulation(BaseSimulation):
    def solve(self):
        if not self.model.is_built:
            raise Exception("Model has not been built")

        # As we put -1 on diagonals we actually solve the negative
        # of the system, so inverse that here...
        # -1 here because we compute the negative of the interferometer
        # matrix. Why? Because the -1 sign only gets applied once along the
        # diagonal rather than for every non-diagonal element. Which means
        # equations are written as they are in math.
        self.out = -1*self._M.solve()
        return self.out

    def active(self):
        return self._M is not None

    def print_matrix(self):
        self._M.print_matrix()

    def _clear_rhs(self):
        return self.M().clear_rhs()

    def set_source(self, field_idx, vector):
        self.M().set_rhs(self.field(*field_idx), vector)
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
        self._M = DenseMatrix(self.name)
        # Initialising the simulation expects there to be a self._M class that handles the
        # matrix build/memory/etc. This must be set before initialising.
        self._initialise()

        self._M.construct()
        self._fill()
        global M
        M = self._M.M
        return self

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

    def __exit__(self, type_, value, traceback):
        self._unbuild()

        self._M           = None
        self._Mq          = None
        self._submatrices = None

