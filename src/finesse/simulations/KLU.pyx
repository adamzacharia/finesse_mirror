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
        for det in self.model.detectors:
            if isinstance(det, NoiseDetector):
                noise_M = self._noise_matrices[det.noise_type]
                det.fill_selection_vector(self)
                rhs = self._M.solve(transpose=True, conjugate=True, rhs_key=det.name)
                for i in range(self._M.num_equations):
                    noise_M.set_rhs(i, rhs[i])
                noise_M.zgemv(rhs)
                ret = self._M.solve(transpose=False, conjugate=False, rhs_key=det.name)
                det.set_v(ret)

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
            if hasattr(el, "_wants_rhs") and el._wants_rhs:
                self._M.get_rhs_index(el.name)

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
