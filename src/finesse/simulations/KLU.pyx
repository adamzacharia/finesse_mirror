# cython: profile=True

"""
Sub-module consisting of the :class:`.Simulation` for
performing specific executions of a :class:`.Model`.
"""

import logging
import numpy as np
import gc

from finesse.config import FinesseConfig
from finesse.cmatrix import KLUMatrix
from finesse.cmatrix cimport KLUMatrix
from finesse.simulations.basematrix cimport MatrixSystemSolver

LOGGER = logging.getLogger(__name__)

from finesse.components.modulator import Modulator
from finesse.components.general import NoiseType
from finesse.detectors.general import Detector, NoiseDetector
from finesse.detectors.workspace import DetectorWorkspace

class KLUStatWorkspace(DetectorWorkspace):
    pass

class KLUStatsDetector(Detector):
    """
    A detector that can be used to output some of the KLU solver statistics.
    """

    def __init__(self, name, matrix, stat):
        Detector.__init__(self, name, None, dtype=np.float64, label="a.u")
        self.stat = stat.lower()
        self.matrix = matrix.lower()
        if matrix.lower() not in ('carrier', 'signal'):
            raise Exception("Matrix setting must be either `carrier` or `signal`")
        if stat.lower() not in ('rcond', 'growth', 'condest'):
            raise Exception("Matrix setting must be either 'rcond', 'growth', or 'condest'")

    def _get_workspace(self, sim):
        ws = KLUStatWorkspace(self, sim)
        ws.fn = getattr(sim, self.stat)
        ws.set_output_fn(self.fill)
        return ws

    def fill(self, ws):
        return ws.fn()

cdef class KLUMatrixSystemSolver(MatrixSystemSolver):
    cdef double prev_rcond
    cdef double rcond_diff_lim

    def __init__(self, *args, **kwargs):
        super().__init__(KLUMatrix, *args, **kwargs)
        self.rcond_diff_lim = float(FinesseConfig()['klu']['rcond_diff_lim'])

    cdef solve(self):
        cdef double rcond = (<KLUMatrix>self._M).rcond()
        cdef double diff = abs((self.prev_rcond - rcond)/self.prev_rcond)

        #self._M.print_matrix()

        if diff > self.rcond_diff_lim:
            self._M.factor()
            self.prev_rcond = rcond
        else:
            self._M.refactor()

        self._M.solve()

    cdef solve_noises(self, list workspaces):
        cdef factor = False

        # Modulators couple things differently for the purposes of quantum noise, so we need to
        # refill them here
        if NoiseType.QUANTUM in self._noise_matrices:
            for ws in self.workspaces.to_initial_fill:
                if isinstance(ws.owner, Modulator):
                    ws.owner._fill_quantum_matrix(ws)
                    factor = True
            if factor:
                # We've just introduced a bunch of zeros in the modulator fill, so we definitely
                # need to factor the matrix again
                self._M.factor()

        # First ask all of the noise detectors to fill their selection vectors
        for ws in workspaces:
            ws.fill_selection_vector()

        # Then solve all of these at once
        self._M.solve_extra_rhs(transpose=True, conjugate=True)

        # Next, perform the necessary multiplication for each solved rhs
        # TODO: This should be parallelizable per-noise-source, if we can guarantee that the rhs
        # vectors of the same noise type are contiguous
        for ws in workspaces:
            noise_M = self._noise_matrices[ws.owner.noise_type]
            for name in ws.owner._requested_selection_vectors:
                rhs = self._M.get_rhs_view(name)
                for i in range(self._M.num_equations):
                    noise_M.set_rhs(i, rhs[i])
                noise_M.zgemv(rhs)

        # Solve all of the rhs vectors at once again
        self._M.solve_extra_rhs(transpose=False, conjugate=False)

        # Finally give the results back to the noise detectors
        for ws in workspaces:
            for name in ws.owner._requested_selection_vectors:
                rhs = self._M.get_rhs_view(name)
                ws.set_covariance_matrix(rhs, name)

        # Restore the original signal matrix
        # TODO: is this needed? Probably
        if NoiseType.QUANTUM in self._noise_matrices:
            for ws in self.workspaces.to_initial_fill:
                if isinstance(ws.owner, Modulator):
                    ws.owner._fill_signal_matrix(ws)
            if factor:
                self._M.factor()

    cpdef double rcond(self):
        return (<KLUMatrix>self._M).rcond()

    cpdef double condest(self):
        return (<KLUMatrix>self._M).condest()

    cpdef double rgrowth(self):
        return (<KLUMatrix>self._M).rgrowth()

    cdef construct(self):
        # Initialising the simulation expects there to be a self._M class that handles the
        # matrix build/memory/etc. This must be set before initialising.
        self._M.construct()
        if self.is_signal_matrix:
            for M in self._noise_matrices.values():
                M.construct(diagonal_fill=0)
        # Point output of matrix to RHS view which klu replaces with solution after solving
        self.out_view = self._M.rhs_view[0]

    cdef initial_run(self):
        self.initial_fill()
        self._M.factor()
        self.prev_rcond = self._M.rcond()
        self.fill_rhs()
        self.solve()

    cdef add_noise_matrix(self, object key):
        if key in self._noise_matrices:
            raise ValueError(f"Noise matrix '{key}' already added to system.")
        self._noise_matrices[key] = KLUMatrix(str(key))

    cdef add_rhs(self, unicode key):
        self._M.get_rhs_index(key)

    # def __enter__(self):
    #     """
    #     When entered the Simulation object will create the matrix to be used in
    #     the simulation.

    #     This is where the matrix gets allocated and constructed. It will expect
    #     that the model structure does not change after this until it has been
    #     exited.
    #     """
    #     # Set the matrix method we'll be using to run this simulation
    #     self._M = KLUMatrix(self.name)
    #     # Initialising the simulation expects there to be a self._M class that handles the
    #     # matrix build/memory/etc. This must be set before initialising.

    #     self._initialise()

    #     self._M.construct()
    #     # Point output to RHS view which klu replaces with solution after solving
    #     self.out_view = self._M.rhs_view

    #     self.initial_fill()
    #     self._M.factor()
    #     self.prev_rcond = self._M.rcond()
    #     self.rcond_diff_lim = float(FinesseConfig()['klu']['rcond_diff_lim'])
    #     self.fill_rhs()
    #     self.solve()

    #     return self
