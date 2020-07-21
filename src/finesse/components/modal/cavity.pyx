#cython: boundscheck=False, wraparound=False, initializedcheck=False

from finesse.cymath.complex cimport csqrt, creal, cimag
from finesse.cymath.math cimport acos, sqrt, PI
from finesse.cymath.math cimport sgn

from finesse.simulations.base cimport BaseSimulation
from finesse.tracing.ctracer cimport update_rt_abcd

from finesse.element import Symbol


cdef extern from "constants.h":
    double complex COMPLEX_0


cdef class CavityWorkspace(ElementWorkspace):
    def __init__(self, owner, BaseSimulation sim):
        cdef:
            TraceTree tree
            Py_ssize_t tree_idx

        super().__init__(owner)

        self.tree = None
        for tree_idx in range(sim.trace_forest.N_trees):
            tree = sim.trace_forest.forest[tree_idx]

            if tree.dependency == owner and tree.is_source:
                if self.tree is not None:
                    raise RuntimeError(
                        "Bug encountered! Found multiple trees in the simulation "
                        f"trace forest corresponding to the same cavity {owner.name}"
                    )

                self.tree = tree

        self.is_changing = self.tree is not None

        self.abcd_x = owner._ABCDx
        self.abcd_y = owner._ABCDy

        self.sym_length = owner._length.eval(nogrids=True, keep_changing_symbols=True)
        self.length_is_changing = isinstance(self.sym_length, Symbol)
        if self.length_is_changing:
            self.length = self.sym_length.eval(nogrids=True)
        else:
            self.length = self.sym_length

        self.sym_loss = owner._loss.eval(nogrids=True, keep_changing_symbols=True)
        self.loss_is_changing = isinstance(self.sym_loss, Symbol)
        if self.loss_is_changing:
            self.loss = self.sym_loss.eval(nogrids=True)
        else:
            self.loss = self.sym_loss

        self.sym_finesse = owner._finesse.eval(nogrids=True, keep_changing_symbols=True)
        self.finesse_is_changing = isinstance(self.sym_finesse, Symbol)
        if self.finesse_is_changing:
            self.finesse = self.sym_finesse.eval(nogrids=True)
        else:
            self.finesse = self.sym_finesse

        self.sym_fsr = owner._FSR.eval(nogrids=True, keep_changing_symbols=True)
        self.fsr_is_changing = isinstance(self.sym_fsr, Symbol)
        if self.fsr_is_changing:
            self.fsr = self.sym_fsr.eval(nogrids=True)
        else:
            self.fsr = self.sym_fsr

        self.sym_fwhm = owner._FWHM.eval(nogrids=True, keep_changing_symbols=True)
        self.fwhm_is_changing = isinstance(self.sym_fwhm, Symbol)
        if self.fwhm_is_changing:
            self.fwhm = self.sym_fwhm.eval(nogrids=True)
        else:
            self.fwhm = self.sym_fwhm

        self.sym_tau = owner._tau.eval(nogrids=True, keep_changing_symbols=True)
        self.tau_is_changing = isinstance(self.sym_tau, Symbol)
        if self.tau_is_changing:
            self.tau = self.sym_tau.eval(nogrids=True)
        else:
            self.tau = self.sym_tau

        self.sym_pole = owner._pole.eval(nogrids=True, keep_changing_symbols=True)
        self.pole_is_changing = isinstance(self.sym_pole, Symbol)
        if self.pole_is_changing:
            self.pole = self.sym_pole.eval(nogrids=True)
        else:
            self.pole = self.sym_pole

        self.__update_geometric()

    cdef void __update_geometric(self):
        cdef:
            bint qx_ok, qy_ok

        qx_ok = self.update_eigenmode(cavity_plane.X)
        qy_ok = self.update_eigenmode(cavity_plane.Y)

        self.update_stability(cavity_plane.X)
        self.update_stability(cavity_plane.Y)
        self.is_stable = (
            self.gx > 0.0 and self.gx < 1.0 and
            self.gy > 0.0 and self.gy < 1.0
        )

        if qx_ok:
            self.update_rt_gouy(cavity_plane.X)
            self.update_Df(cavity_plane.X)
            self.update_S(cavity_plane.X)
        else:
            self.qx = COMPLEX_0
            self.rt_gouy_x = 0.0
            self.Df_x = 0.0
            self.Sx = 0.0

        if qy_ok:
            self.update_rt_gouy(cavity_plane.Y)
            self.update_Df(cavity_plane.Y)
            self.update_S(cavity_plane.Y)
        else:
            self.qy = COMPLEX_0
            self.rt_gouy_y = 0.0
            self.Df_y = 0.0
            self.Sy = 0.0

    cdef void update(self):
        # Update all the changing symbolic parameters
        if self.length_is_changing:
            self.length = self.sym_length.eval(nogrids=True)
        if self.loss_is_changing:
            self.loss = self.sym_loss.eval(nogrids=True)
        if self.finesse_is_changing:
            self.finesse = self.sym_finesse.eval(nogrids=True)
        if self.fsr_is_changing:
            self.fsr = self.sym_fsr.eval(nogrids=True)
        if self.fwhm_is_changing:
            self.fwhm = self.sym_fwhm.eval(nogrids=True)
        if self.tau_is_changing:
            self.tau = self.sym_tau.eval(nogrids=True)
        if self.pole_is_changing:
            self.pole = self.sym_pole.eval(nogrids=True)

        # Update round-trip ABCD and dependent params if necessary
        if self.is_changing:
            update_rt_abcd(self.tree, self.abcd_x, self.abcd_y)
            self.__update_geometric()

    cdef bint update_eigenmode(self, cavity_plane plane):
        cdef:
            double[:, ::1] abcd = self.abcd_x if plane == cavity_plane.X else self.abcd_y
            double D_minus_A = abcd[1][1] - abcd[0][0]
            double minus_B = -abcd[0][1]
            double C = abcd[1][0]

            double half_inv_C
            complex_t sqrt_term
            complex_t lower, upper

            complex_t q

        if C == 0.0:
            return False

        half_inv_C = 0.5 / C

        sqrt_term = csqrt(D_minus_A * D_minus_A - 4 * C * minus_B)
        lower = (-D_minus_A - sqrt_term) * half_inv_C
        upper = (-D_minus_A + sqrt_term) * half_inv_C

        if cimag(lower) > 0:
            q = lower
        elif cimag(upper) > 0:
            q = upper
        else:
            return False

        if plane == cavity_plane.X:
            self.qx = q
        else:
            self.qy = q

        return True

    cdef void update_stability(self, cavity_plane plane):
        cdef:
            double[:, ::1] abcd = self.abcd_x if plane == cavity_plane.X else self.abcd_y
            double A = abcd[0][0]
            double D = abcd[1][1]

            double g = 0.5 * (1 + 0.5 * (A + D))

        if plane == cavity_plane.X:
            self.gx = g
        else:
            self.gy = g

    cdef void update_rt_gouy(self, cavity_plane plane):
        cdef:
            double[:, ::1] abcd = self.abcd_x if plane == cavity_plane.X else self.abcd_y
            double g = self.gx if plane == cavity_plane.X else self.gy
            double B = abcd[0][1]

            double gouy = 2.0 * acos(sgn(B) * sqrt(g))

        if plane == cavity_plane.X:
            self.rt_gouy_x = gouy
        else:
            self.rt_gouy_y = gouy

    cdef void update_Df(self, cavity_plane plane):
        cdef:
            double gouy = self.rt_gouy_x if plane == cavity_plane.X else self.rt_gouy_y

            double df = 0.5 * self.fsr * gouy / PI

        if gouy > PI:
            df = self.fsr - df

        if plane == cavity_plane.X:
            self.Df_x = df
        else:
            self.Df_y = df

    cdef void update_S(self, cavity_plane plane):
        cdef:
            double gouy = self.rt_gouy_x if plane == cavity_plane.X else self.rt_gouy_y

            double s = 0.5 * self.finesse * gouy / PI

        if gouy > PI:
            s = self.finesse - s

        if plane == cavity_plane.X:
            self.Sx = s
        else:
            self.Sy = s
