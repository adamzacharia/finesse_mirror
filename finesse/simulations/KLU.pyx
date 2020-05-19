# cython: profile=True

"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import numpy as np
import gc

from finesse.cmatrix import KLUMatrix
from finesse.cmatrix cimport KLUMatrix
from finesse.simulations.basematrix cimport BaseMatrixSimulation
from finesse.simulations.basematrix import BaseMatrixSimulation

LOGGER = logging.getLogger(__name__)

cdef class KLUSimulation(BaseMatrixSimulation):
    cdef solve(self):
        self._M.refactor()
        self._M.solve()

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

        if self._initialise():
            raise Exception("Initial state of model is invalid, unable to continue.")

        self._M.construct()
        # Point output to RHS view which klu replaces with solution after solving
        self.out_view = self._M.rhs_view

        self.initial_fill()
        self._M.factor()
        self.fill_rhs()
        self.solve()

        # TODO ddb: this should be chcking audio and that we have quantum calculations going on
        # TODO ddb: create sparse noise source matrix
        # TODO ddb: noise calculations probably more generic than just quantum
        # if self.is_audio:
        #     self._Mq = np.zeros(self._M.num_equations)

        return self

    def __exit__(self, type_, value, traceback):
        self._unbuild()
        self._clear_workspace()
        self._submatrices = None

        # Code below can be used in debug mode to determine if anyone is keeping any
        # references to this matrix object, meaning it's memory can't be freed.
        # This takes ~20ms to do so makes a difference for quick models. Maybe we need
        # a debug mode

        #_ref = self._M
        self._M = None

        # refs = gc.get_referrers(_ref)
        # Nref = len(refs)
        # if Nref > 0:
        #     LOGGER.warn(
        #         f"Something other than the Simulation object (N={Nref}) is keeping"
        #         f" a reference to the matrix object {repr(self._M)}."
        #         " Could lead to excessive memory usage if not released."
        #     )
        #     for _ in refs:
        #         LOGGER.warn(f" - {repr(_)}")
        #del _ref
