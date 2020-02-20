#cython: boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np

from finesse.cmath.cmath cimport conj, cexp
from finesse.cmath.cmath cimport exp, sqrt, cos, sin
from finesse.cmath.cmath cimport isfinite
from finesse.cmath cimport complex_t # type: np.complex128_t (i.e. double complex)
from finesse.cmath cimport Math # namespace of common mathematical routines
from finesse.cmath cimport ComplexMath # namespace of complex mathematical routines
from finesse.cmath cimport Gaussian # namespace of Gaussian beam routines

from finesse.simulations cimport BaseSimulation

cdef extern from "../constants.h":
    long double PI
    double C_LIGHT


def mirror_fill(object mirror, BaseSimulation sim, dict values, double lambda0):
    cdef:
        double f0 = C_LIGHT / lambda0
        double k0 = 2 * PI / lambda0

        complex_t _it = 1.0j * sqrt(values['T'])
        double _r = sqrt(values['R'])

        double phi = Math.radians(values['phi'])
        double phi_scaled
        complex_t _tuning
        complex_t _ctuning

        double mass = values['mass']
        complex_t signal_gain = values['signal_gain']

        double fval # current value of the frequency object
        double f_car # current value of the frequency object's carrier
        double x_scale = 1e-9 # scaling for optical signals to motion

        # scaling factors for longitudinal motion
        # TODO (phil): should this k be carrier-specific?
        complex_t long_to_field = 1j * k0 * _r * x_scale
        complex_t field_to_long

        BaseSimulation carrier
        Py_ssize_t _i
        np.ndarray[complex_t, ndim=2] c_p1_i, c_p2_i, c_p1_o, c_p2_o

        bint is_lower_sb
        # NOTE (sjr) see TODO in simulations/base.py line 427

        #object[::1] freqs_view = sim._frequencies
        #Py_ssize_t Nfreqs = freqs_view.shape[0]
        #Py_ssize_t freq_idx

    signal_gain = 1 / k0 # TODO: remove
    signal_gain /= x_scale
    # When a mirror has mass, default to applying a force rather than a
    # direct movement of the mirror.
    if isfinite(mass):
        signal_gain *= -1

    for freq in sim.frequencies:
        #freq = freqs_view[freq_idx]
        fval = <double>freq.f

        # Need to conjugate lower sideband in audio calculations
        is_lower_sb = sim._audio_freq and freq.audio_order == -1

        phi_scaled = phi * (1 + fval / f0)

        _tuning = cexp(2.0j * phi_scaled)
        _ctuning = conj(_tuning)



        # TODO (sjr) these context manager calls are expensive (see matrixfill.html), need
        #            an alternative if we find that this function needs more optimisation
        with sim.component_edge_fill(mirror, 'p1.i->p1.o', freq, freq, is_lower_sb) as mat:
            np.multiply(_r * _tuning, mirror.K11, out=mat[:])

        with sim.component_edge_fill(mirror, 'p2.i->p2.o', freq, freq, is_lower_sb) as mat:
            np.multiply(_r * _ctuning, mirror.K22, out=mat[:])

        with sim.component_edge_fill(mirror, 'p1.i->p2.o', freq, freq, is_lower_sb) as mat:
            np.multiply(_it, mirror.K12, out=mat[:])

        with sim.component_edge_fill(mirror, 'p2.i->p1.o', freq, freq, is_lower_sb) as mat:
            np.multiply(_it, mirror.K21, out=mat[:])

        if sim._audio_freq:
            carrier = sim.DC
            f_car = <double>carrier.frequencies[freq.audio_carrier_index].f

            with sim.component_edge_fill(
                mirror, "phase_sig.i->mech.z", None, None
            ) as mat:
                mat[:] = np.atleast_2d(signal_gain)

            # Carrier field amplitudes
            _i = carrier.field(mirror.p1.i, freq.audio_carrier_index, 0)
            c_p1_i = np.atleast_2d(carrier.out[_i:(_i + sim._Nhom)]).T

            _i = carrier.field(mirror.p2.i, freq.audio_carrier_index, 0)
            c_p2_i = np.atleast_2d(carrier.out[_i:(_i + sim._Nhom)]).T

            _i = carrier.field(mirror.p1.o, freq.audio_carrier_index, 0)
            c_p1_o = np.atleast_2d(carrier.out[_i:(_i + sim._Nhom)]).T

            _i = carrier.field(mirror.p2.o, freq.audio_carrier_index, 0)
            c_p2_o = np.atleast_2d(carrier.out[_i:(_i + sim._Nhom)]).T

            # -------------------------------------------------
            # Optical to mechanical connections
            # -------------------------------------------------
            # - Longitudinal
            # -------------------------------------------------
            field_to_long = free_mass_tf(fval - f_car) / (mass * C_LIGHT * x_scale)

            with sim.component_edge_fill(
                mirror, 'p1.i->mech.z', freq, None
            ) as mat:
                if is_lower_sb:
                    np.multiply(-1 * field_to_long, c_p1_i.T, out=mat[:])
                else:
                    np.multiply(-1 * field_to_long, c_p1_i.conj().T, out=mat[:])

            with sim.component_edge_fill(
                mirror, 'p1.o->mech.z', freq, None
            ) as mat:
                if is_lower_sb:
                    np.multiply(-1 * field_to_long, c_p1_o.T, out=mat[:])
                else:
                    np.multiply(-1 * field_to_long, c_p1_o.conj().T, out=mat[:])

            with sim.component_edge_fill(
                mirror, 'p2.i->mech.z', freq, None
            ) as mat:
                if is_lower_sb:
                    np.multiply(field_to_long, c_p2_i.T, out=mat[:])
                else:
                    np.multiply(field_to_long, c_p2_i.conj().T, out=mat[:])

            with sim.component_edge_fill(
                mirror, 'p2.o->mech.z', freq, None
            ) as mat:
                if is_lower_sb:
                    np.multiply(field_to_long, c_p2_o.T, out=mat[:])
                else:
                    np.multiply(field_to_long, c_p2_o.conj().T, out=mat[:])

            # -------------------------------------------------
            # Mechanical to optical connections
            # -------------------------------------------------
            # - Longitudinal
            # -------------------------------------------------
            # We can't reuse the mirror scattering matrix on reflection here,
            # as the generated sidebands only propagate 1 "tuning distance", so
            # _tuning is not correct anymore.

            _tuning = cexp(1j * phi * (1 + fval / f0 + f_car / f0))
            _ctuning = conj(_tuning)

            with sim.component_edge_fill(
                mirror, 'mech.z->p1.o', None, freq, is_lower_sb
            ) as mat:
                np.dot(mirror.K11, long_to_field * c_p1_i * _tuning, out=mat[:])


            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            with sim.component_edge_fill(
                mirror, 'mech.z->p2.o', None, freq, is_lower_sb
            ) as mat:
                np.dot(mirror.K22, -1 * long_to_field * c_p2_i * _ctuning, out=mat[:])


def beamsplitter_fill(object beamsplitter, BaseSimulation sim, dict values, double lambda0):
    cdef:
        double f0 = C_LIGHT / lambda0

        complex_t _it = 1.0j * sqrt(values['T'])
        double _r = sqrt(values['R'])

        double phi = Math.radians(values['phi'])
        double phi_scaled

        complex_t _tuning
        complex_t _ctuning
        double _cos_alpha = cos(Math.radians(values['alpha']))

        double fval

        bint is_lower_sb

    for freq in sim.frequencies:
        fval = <double>freq.f
        phi_scaled = phi * (1 + fval / f0)

        _tuning = cexp(2.0j * phi_scaled * _cos_alpha)
        _ctuning = conj(_tuning)

        # Need to conjugate lower sideband in audio calculations
        is_lower_sb = sim._audio_freq and freq.audio_order == -1

        with sim.component_edge_fill(
            beamsplitter, "p1.i->p2.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_r * _tuning, beamsplitter.K12, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p2.i->p1.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_r * _tuning, beamsplitter.K21, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p3.i->p4.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_r * _ctuning, beamsplitter.K34, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p4.i->p3.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_r * _ctuning, beamsplitter.K43, out=mat[:])


        with sim.component_edge_fill(
            beamsplitter, "p1.i->p3.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_it, beamsplitter.K13, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p2.i->p4.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_it, beamsplitter.K24, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p3.i->p1.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_it, beamsplitter.K31, out=mat[:])

        with sim.component_edge_fill(
            beamsplitter, "p4.i->p2.o", freq, freq, is_lower_sb
        ) as mat:
            np.multiply(_it, beamsplitter.K42, out=mat[:])

def space_fill(object space, BaseSimulation sim, dict values, bint zero_tem00_gouy):
    cdef:
        double pre_factor = 2 * PI * values['nr'] * values['L'] / C_LIGHT
        double fval
        double phi

        double gouy_x = space._gouy_x
        double gouy_y = space._gouy_y

        #object[::1] freqs_view = sim._frequencies
        #Py_ssize_t Nfreqs = freqs_view.shape[0]
        #Py_ssize_t freq_idx

    for freq in sim.frequencies:
    #for freq_idx in range(Nfreqs):
        #freq = freqs_view[freq_idx]
        fval = <double>freq.f
        phi = pre_factor * fval

        if zero_tem00_gouy:
            a = np.exp(
                    1j * (
                        -phi
                        + space._n * gouy_x
                        + space._m * gouy_y
                    )
                )
        else:
            a = np.exp(
                    1j * (
                        -phi
                        + (space._n + 0.5) * gouy_x
                        + (space._m + 0.5) * gouy_y
                    )
                )

        with sim.component_edge_fill(space, 'p1.i->p2.o', freq, freq) as mat:
            mat[:] = a
        with sim.component_edge_fill(space, 'p2.i->p1.o', freq, freq) as mat:
            mat[:] = a

    if sim._audio_freq:
        di = np.diag_indices(sim.nhoms)
        if di == (np.zeros(1), np.zeros(1)): di = 0

        for freq in sim.frequencies:
        #for freq_idx in range(Nfreqs):
            #freq  = freqs_view[freq_idx]

            # conjugate lower sideband of signal matrix
            if freq.audio_order == -1:
                with sim.component_edge_fill(space, 'p1.i->p2.o', freq, freq) as mat:
                    mat[:][di] = mat[:][di].conjugate()
                with sim.component_edge_fill(space, 'p2.i->p1.o', freq, freq) as mat:
                    mat[:][di] = mat[:][di].conjugate()

        if space.phase_sig.enabled:
            space._fill_space_phase_signal(sim)


def laser_fill_rhs(object laser, BaseSimulation sim, dict values, int fsrc_index, int[:, ::1] homs):
    cdef:
        double P = values['P']
        double phase = values["phase"]
        double epsilon0_c = sim.model._EPSILON0_C
        complex_t pc # power coefficient of mode
        dict power_coeffs = laser.power_coeffs

        # Carrier laser injection
        complex_t Ein = sqrt(2 * P / epsilon0_c) * cexp(1.0j * Math.radians(phase))

        Py_ssize_t i
        Py_ssize_t N = homs.shape[0]
        int n, m

    for i in range(N):
        n = homs[i][0]
        m = homs[i][1]

        pc = power_coeffs.get((n, m), 0 + 0j)

        sim.set_source(
            field_idx = (laser.p1.o, fsrc_index, i),
            vector = Ein*pc,
        )

cdef complex_t free_mass_tf(double f) nogil:
    cdef:
        double PI2 = 2 * PI
        complex_t num = 1 + 0j
        double denom = -1 * (PI2 * f) * (PI2 * f)

    return num / denom

cdef complex_t transfer_func(double gain, double phase, const complex_t[::1] poles,
        const complex_t[::1] zeros, double f) nogil:
    cdef:
        double PI2 = 2 * PI
        complex_t s = 1j * PI2 * f
        complex_t num = gain * cexp(1j * phase)
        complex_t denom = 1
        Py_ssize_t Nz = zeros.shape[0]
        Py_ssize_t Np = poles.shape[0]
        Py_ssize_t i

    for i in range(Nz):
        num *= s - zeros[i];
    for i in range(Np):
        denom *= s - poles[i]
    return num / denom
