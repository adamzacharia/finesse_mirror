#cython: boundscheck=False
#cython: wraparound=False
#cython: initializedcheck=False

from finesse.cmath.cmath cimport carg, conj, creal, cimag, csqrt # complex.h functions
from finesse.cmath.cmath cimport exp, sqrt # math.h functions
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines
from finesse.cmath cimport ComplexMath # namespace of complex mathematical routines
from finesse.cmath cimport Gaussian # namespace of Gaussian beam routines

cdef extern from "../constants.h":
    double complex COMPLEX_0 # 0 + 0i
    double complex COMPLEX_1 # 1 + 0i
    double complex COMPLEX_I # 0 + 1i

def ccd_output(
    DC, node, double[::1] freqs, int[:, ::1] homs, complex_t qx, complex_t qy, double nr,
    double lambda0, double[::1] x, double[::1] y, complex_t[:, ::1] out,
    f=None
):
    cdef:
        int n, m
        Py_ssize_t freq_idx, field_idx, i, j
        double freq
        complex_t at1, at2
        complex_t z_ij = COMPLEX_0
        double phase
        double xval, yval
        Py_ssize_t Nfreqs = freqs.shape[0]
        Py_ssize_t Nfields = homs.shape[0]
        Py_ssize_t Npts = x.shape[0]

    if f is not None:
        for i in range(Npts):
            xval = x[i]
            for j in range(Npts):
                z_ij = COMPLEX_0
                yval = y[j]
                for freq_idx in range(Nfreqs):
                    freq = freqs[freq_idx]
                    if Math.float_eq(freq, f):
                        at1 = COMPLEX_0
                        for field_idx in range(Nfields):
                            n = homs[field_idx][0]
                            m = homs[field_idx][1]

                            phase = n * Gaussian.gouy(qx) + m * Gaussian.gouy(qy)

                            at1 += (
                                ComplexMath.u_nm(n, m, qx, qy, xval, yval, nr, lambda0)
                                * ComplexMath.z_by_phr(
                                    DC.get_DC_out(node, freq_idx, field_idx), -phase
                                )
                            )

                        z_ij += at1

                out[j][i] = z_ij
