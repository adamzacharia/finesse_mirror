#cython: profile=True, boundscheck=False, wraparound=False, initializedcheck=False

cimport numpy as np
import numpy as np
cimport cython
from scipy.special import jn

from finesse.cmath.cmath cimport conj, cexp
from finesse.cmath.cmath cimport exp, sqrt, cos, sin, asin
from finesse.cmath.cmath cimport isfinite
from finesse.cmath cimport complex_t, Math # type: np.complex128_t (i.e. double complex)

from finesse.simulations.base cimport BaseSimulation, frequency_info_t, ModelData
from finesse.knm cimport KnmMatrix
from finesse.cmatrix cimport SubCCSView, SubCCSView1DArray
from finesse.element cimport Parameter, ParameterState

from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues, FillFuncWrapper
from finesse.components.modal.mirror cimport mirror_connections

from cpython.ref cimport PyObject, Py_XINCREF, Py_XDECREF
from libc.string cimport strcmp, memcpy
from libc.stdlib cimport free, calloc

ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_11

cdef extern from "../constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD

cdef class BeamsplitterConnections:
    def __cinit__(self, BaseSimulation sim):
        # Only 1D arrays of views as spaces don't
        # couple frequencies together.
        Nf = sim.num_frequencies
        self.P1i_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_P4o = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.P1i_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_P4o = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_P2o = SubCCSView1DArray(sim.num_frequencies)

        self.P1i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P1o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P2o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P3i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P3o_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P4i_Z = SubCCSView1DArray(sim.num_frequencies)
        self.P4o_Z = SubCCSView1DArray(sim.num_frequencies)

        self.Z_P1o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P2o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P3o = SubCCSView1DArray(sim.num_frequencies)
        self.Z_P4o = SubCCSView1DArray(sim.num_frequencies)

        self.SIGPHS_Z = SubCCSView1DArray(sim.num_frequencies)

cdef class BeamsplitterValues(BaseCValues):
    def __init__(self):
        cdef ptr_tuple_11 ptr = (&self.R, &self.T, &self.L, &self.phi, &self.Rcx, &self.Rcy, &self.xbeta, &self.ybeta, &self.mass, &self.signal_gain, &self.alpha)
        cdef tuple params = ("R","T","L","phi","Rcx","Rcy","xbeta","ybeta","mass","signal_gain","alpha")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class BeamsplitterWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim, refill):
        super().__init__(
            owner,
            sim,
            refill,
            BeamsplitterConnections(sim),
            BeamsplitterValues()
        )
        self.bc = self.connections
        self.bv = self.values
        if sim.DC is not None:
            self.car_p1o_rhs_idx = sim.DC.node_info[owner.p1.o]['rhs_index']
            self.car_p1i_rhs_idx = sim.DC.node_info[owner.p1.i]['rhs_index']
            self.car_p2o_rhs_idx = sim.DC.node_info[owner.p2.o]['rhs_index']
            self.car_p2i_rhs_idx = sim.DC.node_info[owner.p2.i]['rhs_index']
            self.car_p3o_rhs_idx = sim.DC.node_info[owner.p3.o]['rhs_index']
            self.car_p3i_rhs_idx = sim.DC.node_info[owner.p3.i]['rhs_index']
            self.car_p4o_rhs_idx = sim.DC.node_info[owner.p4.o]['rhs_index']
            self.car_p4i_rhs_idx = sim.DC.node_info[owner.p4.i]['rhs_index']
            self.car_p_num_hom = sim.DC.node_info[owner.p1.o]['nhoms']
            assert((
                sim.DC.node_info[owner.p1.o]['nhoms'] ==
                sim.DC.node_info[owner.p2.o]['nhoms'] ==
                sim.DC.node_info[owner.p3.o]['nhoms'] ==
                sim.DC.node_info[owner.p4.o]['nhoms'] ==
                sim.DC.node_info[owner.p1.i]['nhoms'] ==
                sim.DC.node_info[owner.p2.i]['nhoms'] ==
                sim.DC.node_info[owner.p3.i]['nhoms'] ==
                sim.DC.node_info[owner.p4.i]['nhoms']

                )
            )

beamsplitter_fill = FillFuncWrapper.make_from_ptr(c_beamsplitter_fill)
cdef object c_beamsplitter_fill(ConnectorWorkspace cws):
    r"""
    Fills the sub-matrix of the interferometer matrix held by `sim`, corresponding
    to the `beamsplitter` component.

    A beam splitter is similar to a mirror except for the extra parameter :math:`\alpha`,
    which indicates the angle of incidence of the incoming beams, and that it has four
    ports with two couplings each. This is shown in :numref:`fig_bs_couplings`. See
    :func:`mirror_fill` for details on the common surface arguments.

    .. _fig_bs_couplings:
    .. figure:: ../images/beamsplitter.*
        :align: center

        Field couplings at a beam splitter with a representation of the reference plane and
        the angle of incidence.

    Displacement of the beam splitter is assumed to be perpendicular to its optical surface,
    therefore the angle of incidence affects the phase change of the reflected light. This phase
    shift is given by,

    .. math::
        \varphi = 2\phi\frac{\omega}{\omega_0} \cos{\left(\alpha\right)},

    where :math:`omega` is the angular frequency of the reflected light.

    From this (and the details given in :func:`mirror_fill`), for each frequency light field :math:`f`
    in the interferometer, the following quantities are computed in general (including higher-order
    spatial modes) for the field couplings,

    .. math::
        \begin{array}{l}
            \mathrm{bs}_{12} = r K_{12} \exp{\left(i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{21} = r K_{21} \exp{\left(i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{13} = it K_{13},\\
            \mathrm{bs}_{31} = it K_{31},\\
            \mathrm{bs}_{34} = r K_{34} \exp{\left(-i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{43} = r K_{43} \exp{\left(-i 2\phi \left(1 + \frac{f}{f_0}\right) \cos{\alpha} \right)},\\
            \mathrm{bs}_{24} = it K_{24},\\
            \mathrm{bs}_{42} = it K_{42},
        \end{array}

    where :math:`K_{\mathrm{ij}}` are the scattering matrices for each direction (see
    :ref:`scatter_matrices`). Here, each :math:`\mathrm{bs}_{\mathrm{ij}}` term now represents a
    vector of the couplings of all higher-order spatial mode fields present.

    Parameters
    ----------
    beamsplitter : :class:`finesse.components.beamsplitter.Beamsplitter`
        The beamsplitter object to fill.

    sim : :class:`finesse.simulations.base.BaseSimulation`
        A handle to the simulation.

    values : dict
        Dictionary of evaluated model parameters.

    cos_alpha : float
        Cosine of the angle of incidence at the front surface.

    cos_alpha_2 : float
        Cosine of the angle of incidence at the back surface.

    lambda0 : float
        Wavelength of the laser beam light for the model.
    """
    cdef:
        BeamsplitterWorkspace ws = <BeamsplitterWorkspace>cws
        double f0 = C_LIGHT / ws.sim.model_data.lambda0
        double k0 = 2 * PI / ws.sim.model_data.lambda0

        complex_t _it = 1.0j * sqrt(ws.bv.T)
        double _r = sqrt(ws.bv.R)

        double phi = Math.radians(ws.bv.phi)
        double phase_shift

        complex_t _tuning
        complex_t _ctuning

        double fval # current value of the frequency object
        double f_car # current value of the frequency object's carrier
        double x_scale = ws.sim.model_data.x_scale # scaling for optical signals to motion

        # scaling factors for longitudinal motion
        # TODO (phil): should this k be carrier-specific?
        complex_t long_to_field = 1j * k0 * _r * x_scale
        complex_t field_to_long

        BaseSimulation carrier
        Py_ssize_t _i
        const complex_t *c_p1_i
        const complex_t *c_p2_i
        const complex_t *c_p3_i
        const complex_t *c_p4_i
        const complex_t *c_p1_o
        const complex_t *c_p2_o
        const complex_t *c_p3_o
        const complex_t *c_p4_o

        bint is_lower_sb
        frequency_info_t freq

    ws.cos_alpha = cos(DEG2RAD*ws.bv.alpha)
    ws.cos_alpha_2 = cos(asin(ws.nr1 / ws.nr2 * sin(DEG2RAD * ws.bv.alpha)))

    for i in range(ws.sim.num_frequencies):
        freq = ws.sim.frequency_info[i]
        phase_shift = 2.0 * phi * (1 + freq.f / f0)

        _tuning = cexp(1.0j * phase_shift * ws.cos_alpha)
        _ctuning = cexp(-1.0j * phase_shift * ws.cos_alpha_2)

        (<SubCCSView>ws.bc.P1i_P2o.views[freq.index]).fill_za_zm_2(_r * _tuning, ws.K12.ptr, ws.K12.stride1, ws.K12.stride2)
        (<SubCCSView>ws.bc.P2i_P1o.views[freq.index]).fill_za_zm_2(_r * _tuning, ws.K21.ptr, ws.K21.stride1, ws.K21.stride2)

        (<SubCCSView>ws.bc.P3i_P4o.views[freq.index]).fill_za_zm_2(_r * _ctuning, ws.K34.ptr, ws.K34.stride1, ws.K34.stride2)
        (<SubCCSView>ws.bc.P4i_P3o.views[freq.index]).fill_za_zm_2(_r * _ctuning, ws.K43.ptr, ws.K43.stride1, ws.K43.stride2)

        (<SubCCSView>ws.bc.P1i_P3o.views[freq.index]).fill_za_zm_2(_it, ws.K13.ptr, ws.K13.stride1, ws.K13.stride2)
        (<SubCCSView>ws.bc.P3i_P1o.views[freq.index]).fill_za_zm_2(_it, ws.K31.ptr, ws.K31.stride1, ws.K31.stride2)

        (<SubCCSView>ws.bc.P2i_P4o.views[freq.index]).fill_za_zm_2(_it, ws.K24.ptr, ws.K24.stride1, ws.K24.stride2)
        (<SubCCSView>ws.bc.P4i_P2o.views[freq.index]).fill_za_zm_2(_it, ws.K42.ptr, ws.K42.stride1, ws.K42.stride2)

        if ws.sim.is_audio:
        #     carrier = sim.DC
        #     f_car = <double>carrier.frequencies[freq.audio_carrier_index].f

        #     with sim.component_edge_fill(
        #         beamsplitter, "phase_sig.i->mech.z", None, None
        #     ) as mat:
        #         mat[:] = np.atleast_2d(signal_gain)

        #     # Carrier field amplitudes
        #     _i = carrier.field(beamsplitter.p1.i, freq.audio_carrier_index, 0)
        #     c_p1_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p2.i, freq.audio_carrier_index, 0)
        #     c_p2_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p3.i, freq.audio_carrier_index, 0)
        #     c_p3_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p4.i, freq.audio_carrier_index, 0)
        #     c_p4_i = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p1.o, freq.audio_carrier_index, 0)
        #     c_p1_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p2.o, freq.audio_carrier_index, 0)
        #     c_p2_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p3.o, freq.audio_carrier_index, 0)
        #     c_p3_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     _i = carrier.field(beamsplitter.p4.o, freq.audio_carrier_index, 0)
        #     c_p4_o = np.atleast_2d(carrier.out[_i:(_i + sim.nhoms)]).T

        #     # -------------------------------------------------
        #     # Optical to mechanical connections
        #     # -------------------------------------------------
        #     # - Longitudinal
        #     # -------------------------------------------------
        #     field_to_long = free_mass_tf(fval - f_car) / (mass * C_LIGHT * x_scale)

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p1.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_i.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p1.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_o.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p1_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p2.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_i.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p2.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_o.T, out=mat[:])
        #         else:
        #             np.multiply(-1 * field_to_long * cos_alpha, c_p2_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p3.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_i.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p3.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_o.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p3_o.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p4.i->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_i.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_i.conj().T, out=mat[:])

        #     with sim.component_edge_fill(
        #         beamsplitter, 'p4.o->mech.z', freq, None
        #     ) as mat:
        #         if is_lower_sb:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_o.T, out=mat[:])
        #         else:
        #             np.multiply(field_to_long * cos_alpha_2, c_p4_o.conj().T, out=mat[:])


            # -----------------------------------------------------------------
            # Mechanical to optical connections
            # -----------------------------------------------------------------
            # - Longitudinal
            # -----------------------------------------------------------------
            # As the output has a mixture of both refl and transmitted we only
            # modulate the incoming and refl'd field so we have to propagate
            # the input

            # Detuning phase is the phase the carrier picks up from reference point
            # to the mirror surface, then scattered into a different frequency and
            # propagated back to the reference point from the mirror surface.
            #
            # phase_shift = phi * (1 + car.f / f0) + phi * (1 + freq.f/f0)
            #             = phi * (2 + (order*fsig + freq.f) / f0)
            phase_shift = phi * (2 + (freq.f + freq.f_car)/f0)
            _tuning = cexp(1.0j * phase_shift * ws.cos_alpha)

            # -----------------------------------------------------------------
            # Signal generation z->p1.o
            # Get incoming carrier field amplitudes
            c_p2_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p2i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P1o[freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K21.ptr, ws.K21.stride1, ws.K21.stride2,
                c_p2_i, 1 # 1D contiguous array from outview
            )
            # -----------------------------------------------------------------
            # Signal generation z->p2.o
            # Get incoming carrier field amplitudes
            c_p1_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p1i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P2o[freq.index]).fill_za_zmv (
                long_to_field*_tuning,
                ws.K12.ptr, ws.K12.stride1, ws.K12.stride2,
                c_p1_i, 1 # 1D contiguous array from outview
            )

            # Tuning has different cos_alpha_2 because of nr/alpha difference
            _ctuning = conj(cexp(1.0j * phase_shift * ws.cos_alpha_2))
            # -----------------------------------------------------------------
            # Signal generation z->p3.o
            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            c_p4_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p4i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P3o[freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K43.ptr, ws.K43.stride1, ws.K43.stride2,
                c_p4_i, 1 # 1D contiguous array from outview
            )
            # -----------------------------------------------------------------
            # Signal generation z->p4.o
            # extra 180 phase here as we're doing the opposite
            # modulation when looked at from the other side of the mirror
            c_p3_i = &ws.sim.DC.out_view[ws.sim.field_fast_2(
                ws.car_p3i_rhs_idx,
                ws.car_p_num_hom,
                freq.audio_carrier_index,
                0
            )]
            (<SubCCSView>ws.bc.Z_P4o[freq.index]).fill_za_zmv (
                -long_to_field*_ctuning,
                ws.K34.ptr, ws.K34.stride1, ws.K34.stride2,
                c_p3_i, 1 # 1D contiguous array from outview
            )
