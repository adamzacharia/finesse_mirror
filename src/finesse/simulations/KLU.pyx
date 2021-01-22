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
from finesse.simulations.basematrix cimport BaseMatrixSimulation
from finesse.simulations.basematrix import BaseMatrixSimulation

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

    def _get_workspace(self, sims):
        ws = KLUStatWorkspace(self, sims)

        for sim in sims:
            if self.matrix == sim.name:
                ws.sim = sim
                break
        ws.fn = getattr(sim, self.stat)
        ws.set_output_fn(self.fill)
        return ws

    def fill(self, ws):
        return ws.fn()

cdef class KLUSimulation(BaseMatrixSimulation):
    cdef double prev_rcond
    cdef double rcond_diff_lim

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

    cdef solve_noises(self):
        cdef workspaces = []
        cdef factor = False

        # TODO (phil): this list of noisedetector workspaces should be built earlier, but I'm not
        # sure where - in the model, or in the simulation?
        for ws in self.model._detector_workspaces:
            if isinstance(ws.owner, NoiseDetector):
                workspaces.append(ws)

        # Modulators couple things differently for the purposes of quantum noise, so we need to
        # refill them here
        if NoiseType.QUANTUM in self._noise_matrices:
            for ws in self.workspaces:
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
            for ws in self.workspaces:
                if isinstance(ws.owner, Modulator):
                    ws.owner._fill_matrix(ws)
            if factor:
                self._M.factor()

    cpdef double rcond(self):
        return (<KLUMatrix>self._M).rcond()

    cpdef double condest(self):
        return (<KLUMatrix>self._M).condest()

    cpdef double rgrowth(self):
        return (<KLUMatrix>self._M).rgrowth()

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

        # Also create any noise input matrices we'll be needing
        self._noise_matrices = dict()
        if self.is_audio:
            self._initialise_noise_sources()
        for noise_type in self.noise_sources.keys():
            self._noise_matrices[noise_type] = KLUMatrix(str(noise_type))

        # Initialising the simulation expects there to be a self._M class that handles the
        # matrix build/memory/etc. This must be set before initialising.

        # TODO: This shouldn't be iterated through here
        for el in self.model.elements.values():
            if hasattr(el, "_requested_selection_vectors"):
                for rhs in el._requested_selection_vectors:
                    self._M.get_rhs_index(rhs)

        self._initialise()

        self._M.construct()
        for matrix in self._noise_matrices.values():
            matrix.construct(diagonal_fill=complex(0, 0))

        # Point output to RHS view which klu replaces with solution after solving
        self.out_view = self._M.rhs_view[0]
        #self._Mq = self._M.rhs

        self.initial_fill()
        self._M.factor()
        self.prev_rcond = self._M.rcond()
        self.rcond_diff_lim = float(FinesseConfig()['klu']['rcond_diff_lim'])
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
