#cython: boundscheck=False, wraparound=False, initializedcheck=False, profile=True

cimport numpy as np
import numpy as np
import cython

from finesse.cymath cimport complex_t
from finesse.cymath.complex cimport conj, creal, cimag, cexp, carg, cabs
from finesse.cymath.complex cimport crotate, cnorm
from finesse.cymath.math cimport sqrt, sin, cos, float_eq
from finesse.cymath.homs cimport in_mask, field_index

from finesse.simulations cimport BaseSimulation
from finesse.simulations.base cimport frequency_info_t
from finesse.components.matrixfill cimport (
    DetectorWorkspace,
    MaskedDetectorWorkspace,
    BaseCValues,
    OutputFuncWrapper,
    fptr_c_fill,
    fptr_c_output,
)
from finesse.element cimport Parameter
from finesse.components.node import NodeType
from finesse.knm cimport KnmMatrix

cimport finesse.constants

from libc.math cimport isnan
from libc.stdlib cimport calloc, realloc, free

ctypedef (double*,) ptr_tuple_1
ctypedef (double*, double*) ptr_tuple_2
ctypedef (double*, double*, double*) ptr_tuple_3
ctypedef (double*, double*, double*, double*) ptr_tuple_4
ctypedef (double*, double*, double*, double*, double*) ptr_tuple_5
ctypedef (double*, double*, double*, double*, double*, double*) ptr_tuple_6
ctypedef (double*, double*, double*, double*, double*, double*, double*) ptr_tuple_7
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_8
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_9
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_10
ctypedef (double*, double*, double*, double*, double*, double*, double*, double*, double*, double*, double*) ptr_tuple_11

cdef extern from "constants.h":
    double complex COMPLEX_0

cdef:
    double NAN = 0.0/0.0


cdef class PD1Values(BaseCValues):
    cdef public:
        double f
        double phase

    def __init__(self):
        cdef ptr_tuple_2 ptr = (&self.f, &self.phase)
        cdef tuple params = ("f", "phase")
        self.setup(params, sizeof(ptr), <double**>&ptr)


cdef class PD1Workspace(DetectorWorkspace):
    cdef public:
        bint output_real
        BaseSimulation DC
        BaseSimulation AC
        int dc_node_id
        int ac_node_id
        int[:,::1] homs
        bint is_f_changing
        bint is_phase_changing
        bint is_audio_mixing
        complex_t Aij
        PD1Values v
    cdef:
        Py_ssize_t num_pre_set_beats
        Py_ssize_t* pre_set_beats[2] # 2 x num_pre_set_beats

    def __cinit__(self, *args):
        self.num_pre_set_beats = 0
        self.pre_set_beats[0] = NULL
        self.pre_set_beats[1] = NULL

    def __init__(self, owner, sims):
        super().__init__(owner, sims, PD1Values())
        self.v = <PD1Values>self.values

    cpdef update_beats(self):
        """
        Requires full initialisation and `self.update_parameter_values` calling
        before using
        """
        cdef:
            list beats = []
            frequency_info_t f1, f2
            Py_ssize_t i, j, n, prev_num_beats

        prev_num_beats = self.num_pre_set_beats

        for i in range(self.DC.num_frequencies):
            f1 = self.DC.frequency_info[i]
            for j in range(self.DC.num_frequencies):
                f2 = self.DC.frequency_info[j]
                if f1.f - f2.f == self.v.f:
                    beats.append((
                        self.DC.field_fast(self.dc_node_id, f1.index, 0),
                        self.DC.field_fast(self.dc_node_id, f2.index, 0),
                    ))

        self.num_pre_set_beats = len(beats)

        if self.num_pre_set_beats > 0:
            if prev_num_beats > 0:
                self.pre_set_beats[0] = <Py_ssize_t*>realloc(
                    self.pre_set_beats[0],
                    self.num_pre_set_beats
                    )
                self.pre_set_beats[1] = <Py_ssize_t*>realloc(
                    self.pre_set_beats[1],
                    self.num_pre_set_beats
                    )
            else:
                self.pre_set_beats[0] = <Py_ssize_t*>calloc(
                    self.num_pre_set_beats,
                    sizeof(Py_ssize_t)
                    )
                self.pre_set_beats[1] = <Py_ssize_t*>calloc(
                    self.num_pre_set_beats,
                    sizeof(Py_ssize_t)
                    )

            for n in range(self.num_pre_set_beats):
                self.pre_set_beats[0][n] = beats[n][0]
                self.pre_set_beats[1][n] = beats[n][1]

        elif prev_num_beats > 0:
            self.__dealloc__()

    def __dealloc__(self):
        if self.pre_set_beats[0] != NULL:
            free(self.pre_set_beats[0])
        if self.pre_set_beats[1] != NULL:
            free(self.pre_set_beats[1])


pd1_AC_output = OutputFuncWrapper.make_from_ptr(c_pd1_AC_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef object c_pd1_AC_output(DetectorWorkspace dws):
    """This expects a `PD1Workspace` input"""
    cdef:
        PD1Workspace ws = <PD1Workspace> dws
        frequency_info_t f1, f2
        Py_ssize_t i, j, n
        complex_t tmp

    ws.Aij = 0

    for i in range(ws.DC.num_frequencies):
        f1 = ws.DC.frequency_info[i]
        tmp = ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index)
        ws.Aij += conj(tmp) * ws.AC.get_DC_out_fast(ws.ac_node_id, f1.audio_upper_index)
        # lower sideband conjugate is modelled
        ws.Aij += tmp * ws.AC.get_DC_out_fast(ws.ac_node_id, f1.audio_lower_index)

    # Factor of two because of signal scaling
    if ws.output_real:
        tmp = ws.Aij*cexp(-1j * ws.v.phase * finesse.constants._DEG2RAD)
        return 2 * tmp.real * ws.AC.model_data.EPSILON0_C * 0.5
    else:
        return 2 * ws.Aij * ws.AC.model_data.EPSILON0_C * 0.5


pd1_DC_output = OutputFuncWrapper.make_from_ptr(c_pd1_DC_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef object c_pd1_DC_output(DetectorWorkspace dws):
    """This expects a `PD1Workspace` input"""
    cdef:
        PD1Workspace ws = <PD1Workspace> dws
        frequency_info_t f1, f2
        Py_ssize_t i, j, k, n
        complex_t tmp

    ws.Aij = 0

    if ws.num_pre_set_beats > 0:
        for n in range(ws.num_pre_set_beats):
            # Get the RHS view indices
            i = ws.pre_set_beats[0][n]
            j = ws.pre_set_beats[1][n]
            for k in range(ws.DC.model_data.num_HOMs):
                ws.Aij += ws.DC.out_view[i+k] * conj(ws.DC.out_view[j+k])
    else:
        # Do dumb thing and check everything if we have/can not optimise
        for i in range(ws.DC.num_frequencies):
            f1 = ws.DC.frequency_info[i]
            for j in range(ws.DC.num_frequencies):
                f2 = ws.DC.frequency_info[j]
                if f1.f - f2.f == ws.v.f:
                    for k in range(ws.DC.model_data.num_HOMs):
                        ws.Aij += (ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index, k) *
                            conj(ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index, k)))

    if ws.v.phase:
        tmp = ws.Aij*cexp(-1j * ws.v.phase * finesse.constants._DEG2RAD)
    else:
        tmp = ws.Aij

    if ws.output_real:
        return tmp.real * ws.DC.model_data.EPSILON0_C * 0.5
    else:
        return tmp * ws.DC.model_data.EPSILON0_C * 0.5


cdef class PD2Values(BaseCValues):
    cdef public:
        double f1
        double phase1
        double f2
        double phase2

    def __init__(self):
        cdef ptr_tuple_4 ptr = (&self.f1, &self.phase1, &self.f2, &self.phase2)
        cdef tuple params = ("f1", "phase1", "f2", "phase2")
        self.setup(params, sizeof(ptr), <double**>&ptr)

cdef class PD2Workspace(DetectorWorkspace):
    cdef public:
        bint output_real
        BaseSimulation DC
        BaseSimulation AC
        int dc_node_id
        int ac_node_id
        int[:,::1] homs
        bint is_f1_changing
        bint is_f2_changing
        bint is_phase1_changing
        bint is_phase2_changing
        bint is_audio_mixing
        complex_t z1
        complex_t z2
        PD2Values v

    def __init__(self, owner, sims):
        super().__init__(owner, sims, PD2Values())
        self.v = <PD2Values>self.values

pd2_DC_output = OutputFuncWrapper.make_from_ptr(c_pd2_DC_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef object c_pd2_DC_output(DetectorWorkspace dws):
    """This expects a `PD2Workspace` input"""
    cdef:
        PD2Workspace ws = <PD2Workspace> dws
        frequency_info_t f1, f2
        Py_ssize_t i, j, k, n
        complex_t tmp, phs
        double f_plus = ws.v.f1 + ws.v.f2
        double f_minus = ws.v.f2 - ws.v.f1

    ws.z1 = 0
    ws.z2 = 0

    for i in range(ws.DC.num_frequencies):
        f1 = ws.DC.frequency_info[i]
        for j in range(ws.DC.num_frequencies):
            f2 = ws.DC.frequency_info[j]
            if f1.f - f2.f == f_plus:
                for k in range(ws.DC.model_data.num_HOMs):
                    ws.z1 += (ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index, k) *
                        conj(ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index, k)))

            if f1.f - f2.f == f_minus:
                for k in range(ws.DC.model_data.num_HOMs):
                    ws.z2 += (ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index, k) *
                        conj(ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index, k)))

    if ws.v.phase1:
        phs = cexp(-1j * ws.v.phase1 * finesse.constants._DEG2RAD)
        tmp = ws.z1 * phs + ws.z2 * conj(phs)
    else:
        tmp = ws.z1 + ws.z2

    if ws.v.phase2:
        tmp *= cexp(-1j * ws.v.phase2 * finesse.constants._DEG2RAD)

    # Factor 1/2 from demod gain
    # And a mystery factor of two to match up with v2
    if ws.output_real:
        return tmp.real * ws.DC.model_data.EPSILON0_C * 0.5 * 0.5
    else:
        return tmp * ws.DC.model_data.EPSILON0_C * 0.5 * 0.5


pd2_AC_output = OutputFuncWrapper.make_from_ptr(c_pd2_AC_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef object c_pd2_AC_output(DetectorWorkspace dws):
    """This expects a `PD2Workspace` input"""
    cdef:
        PD2Workspace ws = <PD2Workspace> dws
        frequency_info_t f1, f2
        Py_ssize_t i, j, n
        complex_t tmp, phs, car1, car2
        double df
        double f_plus = ws.v.f1 + ws.v.f2
        double f_minus = ws.v.f2 - ws.v.f1

    ws.z1 = 0
    ws.z2 = 0

    # Here we loop over each of the carrier beats and apply the relevant signal sideband
    # beats. This should be the equivalent code in signaldiodes but they fill the maxtrix
    # instead.
    for i in range(ws.DC.num_frequencies):
        f1 = ws.DC.frequency_info[i]
        for j in range(ws.DC.num_frequencies):
            f2 = ws.DC.frequency_info[j]
            df = f1.f - f2.f
            if df == -ws.v.f1:
                for k in range(ws.DC.model_data.num_HOMs):
                    car1 = ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index, k)
                    ws.z2 += car1 * ws.AC.get_DC_out_fast(ws.ac_node_id, f2.audio_lower_index, k)

                    car2 = ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index, k)
                    ws.z2 += ws.AC.get_DC_out_fast(ws.ac_node_id, f1.audio_upper_index, k) * conj(car2)

            if df == ws.v.f1:
                for k in range(ws.DC.model_data.num_HOMs):
                    car1 = ws.DC.get_DC_out_fast(ws.dc_node_id, f1.index, k)
                    ws.z1 += car1 * ws.AC.get_DC_out_fast(ws.ac_node_id, f2.audio_lower_index, k)

                    car2 = ws.DC.get_DC_out_fast(ws.dc_node_id, f2.index, k)
                    ws.z1 += ws.AC.get_DC_out_fast(ws.ac_node_id, f1.audio_upper_index, k) * conj(car2)

    phs = cexp(-1j * ws.v.phase1 * finesse.constants._DEG2RAD)
    # 1/2 from cos(X)*cos(Y) = 1/2(cos(X+Y)+cos(X-Y)) expansion
    tmp = (ws.z1 * phs + ws.z2 * conj(phs)) * 0.5

    if ws.v.phase2:
        tmp *= cexp(-1j * ws.v.phase2 * finesse.constants._DEG2RAD)

    # Factor of two because of signal scaling
    if ws.output_real:
        return 2 * tmp.real * ws.DC.model_data.EPSILON0_C * 0.5
    else:
        return 2 * tmp * ws.DC.model_data.EPSILON0_C * 0.5






cdef class PD0Workspace(MaskedDetectorWorkspace):
    cdef public:
        BaseSimulation DC
        int dc_node_id
        Py_ssize_t rhs_index
        Py_ssize_t size

    def __init__(self, owner, sims):
        super().__init__(owner, sims)


pd0_DC_output = OutputFuncWrapper.make_from_ptr(c_pd0_DC_output)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef c_pd0_DC_output(DetectorWorkspace dws):
    """This expects a `PD0Workspace` input. Fast computation of DC power at a node."""
    cdef:
        PD0Workspace ws = <PD0Workspace> dws
        Py_ssize_t i
        double re, im
        double tmp = 0

    for i in range(ws.rhs_index, ws.rhs_index + ws.size):
        re = creal(ws.DC.out_view[i])
        im = cimag(ws.DC.out_view[i])
        tmp += re * re + im * im

    return tmp * ws.DC.model_data.EPSILON0_C * 0.5


pd0_DC_output_masked = OutputFuncWrapper.make_from_ptr(c_pd0_DC_output_masked)
@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
cdef c_pd0_DC_output_masked(DetectorWorkspace dws):
    """This expects a `PD0Workspace` input. Fast computation of DC power at a node where
    a HOM mask has been applied to the PD."""
    cdef:
        PD0Workspace ws = <PD0Workspace> dws
        Py_ssize_t i, j, k
        Py_ssize_t freq_idx
        double re, im
        double tmp = 0

    for i in range(ws.DC.num_frequencies):
        freq_idx = ws.rhs_index + i
        for j in range(ws.num_HOMs):
            k = freq_idx + ws.mode_indices[j]
            re = creal(ws.DC.out_view[k])
            im = cimag(ws.DC.out_view[k])
            tmp += re * re + im * im

    return tmp * ws.DC.model_data.EPSILON0_C * 0.5


cdef class ADWorkspace(DetectorWorkspace):
    cdef public:
        BaseSimulation sim
        Py_ssize_t idx
        object ntype
        double scaling
        bint is_f_changing

    def __init__(self, owner, sims):
        super().__init__(owner, sims)
        self.is_f_changing = owner.f.is_changing
        fval = float(owner.f)
        fs = []
        for sim in sims:
            f = sim.get_frequency_object(fval)
            if f is not None:
                fs.append((f, sim))

        if len(fs) == 0:
            raise Exception(
                f"Amplitude detector {owner.name} could not find a frequency bin at {owner.f}"
            )
        elif len(fs) > 1:
            raise Exception(
                f"Amplitude detector {owner.name} found multiple frequency bins at {owner.f}"
            )

        self.sim = fs[0][1]

        if self.sim.is_modal:
            multi_field_mode = owner.n is None and owner.m is None
            if not multi_field_mode:
                try:
                    hom = self.sim.model.mode_index_map[(owner.n, owner.m)]
                except KeyError:
                    raise Exception(
                        f"Error in amplitude detector {owner.name}:\n"
                        f"    HOM (n={owner.n}, m={owner.m}) not found in the model"
                    )
            else:
                hom = 0
        else:
            multi_field_mode = False
            hom = 0

        self.idx = self.sim.field(owner.node, fs[0][0].index, hom)

        if not multi_field_mode:
            if fs[0][0].audio_order == -1:
                self.set_output_fn(ad_conj_single_field_output)
            else:
                self.set_output_fn(ad_single_field_output)
        else:
            if fs[0][0].audio_order == -1:
                self.set_output_fn(ad_conj_multi_field_output)
            else:
                self.set_output_fn(ad_multi_field_output)

        if owner.node.type == NodeType.OPTICAL:
            self.scaling = sqrt(0.5 * sims[0].model_data.EPSILON0_C)
        elif owner.node.type == NodeType.MECHANICAL:
            self.scaling = self.sim.model_data.x_scale
        else:
            self.scaling = 1


ad_single_field_output = OutputFuncWrapper.make_from_ptr(c_ad_single_field_output)
cdef c_ad_single_field_output(DetectorWorkspace dws):
    cdef ADWorkspace ws = <ADWorkspace> dws
    return ws.scaling * ws.sim.out_view[ws.idx]

ad_conj_single_field_output = OutputFuncWrapper.make_from_ptr(c_ad_conj_single_field_output)
cdef c_ad_conj_single_field_output(DetectorWorkspace dws):
    cdef ADWorkspace ws = <ADWorkspace> dws
    return ws.scaling * conj(ws.sim.out_view[ws.idx])


ad_multi_field_output = OutputFuncWrapper.make_from_ptr(c_ad_multi_field_output)
cdef c_ad_multi_field_output(DetectorWorkspace dws):
    cdef:
        ADWorkspace ws = <ADWorkspace> dws
        complex_t field_amp = COMPLEX_0
        complex_t fields_sum = COMPLEX_0
        double amp = 0.0
        double phase = 0.0
        Py_ssize_t i # field index

    for i in range(ws.sim.model_data.num_HOMs):
        field_amp = ws.sim.out_view[ws.idx + i]
        fields_sum += field_amp
        amp += cnorm(field_amp)

    phase = carg(fields_sum)
    amp = sqrt(amp)

    return amp * cexp(1j * phase)

ad_conj_multi_field_output = OutputFuncWrapper.make_from_ptr(c_ad_conj_multi_field_output)
cdef c_ad_conj_multi_field_output(DetectorWorkspace dws):
    cdef:
        ADWorkspace ws = <ADWorkspace> dws
        complex_t field_amp = COMPLEX_0
        complex_t fields_sum = COMPLEX_0
        double amp = 0.0
        double phase = 0.0
        Py_ssize_t i # field index

    for i in range(ws.sim.model_data.num_HOMs):
        field_amp = conj(ws.sim.out_view[ws.idx + i])
        fields_sum += field_amp
        amp += cnorm(field_amp)

    phase = carg(fields_sum)
    amp = sqrt(amp)

    return amp * cexp(1j * phase)


cdef class PDWorkspace(DetectorWorkspace):
    cdef:
        public BaseSimulation DC
        public BaseSimulation AC
        public Py_ssize_t dc_node_id
        public Py_ssize_t ac_node_id
        public int[:, ::1] homs
        const int[:, ::1] mask
        bint mode_is_network
        double[:, :, :, ::1] beat_factors
        Py_ssize_t num_demod
        Py_ssize_t num_mixes
        double[:, ::1] fmix_view
        double EPSILON0_C
        complex_t[::1] zview

    def __init__(self,
                owner,
                sims,
                int N_demods,
                double EPSILON0_C,
                const int[:, ::1] mask,
                bint mode_is_network,
                beat_factors=None):

        super().__init__(owner, sims)
        self.EPSILON0_C = EPSILON0_C
        self.mask = mask
        self.mode_is_network = mode_is_network
        self.beat_factors = beat_factors
        # Computing values and allocating arrays that will be used throughout
        # the simulation output calculations
        self.num_demod = N_demods
        self.num_mixes = 1 + self.num_demod * (self.num_demod - 1) / 2
        self.fmix_view = np.ones((self.num_mixes, self.num_demod))
        self.zview = np.zeros(self.num_mixes, dtype=np.complex128)
        # TODO ddb - I think the mix table only needs to be made once
        # Might need to update if the demod frequencies change
        _create_mix_table(self.num_demod, self.fmix_view)

### NOTE (sjr) Putting KnmDetector workspace and output function here for now
###            -> seems overkill to make a new .pyx file for just this

cdef class KnmDetectorWorkspace(DetectorWorkspace):
    cdef public:
        int n1, m1, n2, m2
        KnmMatrix knm_matrix

    def __init__(self, owner, sims):
        super().__init__(owner, sims)

knm_detector_output = OutputFuncWrapper.make_from_ptr(c_knm_detector_output)
cdef c_knm_detector_output(DetectorWorkspace dws):
    cdef KnmDetectorWorkspace kdws = <KnmDetectorWorkspace> dws
    return kdws.knm_matrix.coupling(kdws.n1, kdws.m1, kdws.n2, kdws.m2)


def mixer_pd_output(PDWorkspace ws,
                    double[::1] freqs,
                    double[::1] phases,
                    long long[::1] max_phase_indices
):
    cdef:
        Py_ssize_t mix_index
        double f_ref
        complex_t dm_amp
        complex_t power
        # Flag for whether this pd is computing purely a transfer function
        # TODO: Is this really needed, or just an artifact from the past?
        int transfer = 0

    for mix_index in range(ws.num_mixes):
        f_ref = _get_reference_freq(ws.num_demod, mix_index, ws.fmix_view, freqs)
        if ws.beat_factors is not None:
            ws.zview[mix_index] = compute_amplitude_beats(ws, &transfer, f_ref)
        else:
            ws.zview[mix_index] = compute_amplitude(ws, &transfer, f_ref)

    dm_amp = _set_demodulation_phase(
        ws.num_demod, ws.zview, ws.fmix_view, ws.num_mixes, phases, max_phase_indices
    )
    power = _get_demodulation_signal(
        ws.num_demod, dm_amp, phases, max_phase_indices, ws.EPSILON0_C, ws.mode_is_network, transfer
    )

    return power


cdef _create_mix_table(Py_ssize_t num_demod, double[:, ::1] fmix_view):
    cdef:
        int num_mixes = 1

        Py_ssize_t demod_index_outer, demod_index_inner, mix_permutation_index

        np.ndarray[double, ndim=1] fmix_tmp = np.ones(num_demod)
        double[::1] fmix_tmp_view = fmix_tmp

    for demod_index_outer in range(1, num_demod):
        for mix_permutation_index in range(demod_index_outer, 0, -1):
            num_mixes += 1
            fmix_tmp_view[mix_permutation_index - 1] *= -1

            for demod_index_inner in range(num_demod):
                fmix_view[num_mixes - 1][demod_index_inner] = fmix_tmp_view[demod_index_inner]


def dc_pd_output(PDWorkspace ws):
    cdef:
        complex_t power = COMPLEX_0
        int transfer = 0

    if ws.beat_factors is not None:
        power = compute_amplitude_beats(ws, &transfer)
    else:
        power = compute_amplitude(ws, &transfer)

    return power.real * ws.EPSILON0_C * 0.5


cdef double _get_reference_freq(
    Py_ssize_t num_demod,
    Py_ssize_t mix_index,
    double[:, ::1] fmix_view,
    double[::1] freqs
) nogil:
    cdef:
        double f_ref = 0.0
        Py_ssize_t demod_index

    for demod_index in range(num_demod):
        f_ref += fmix_view[mix_index][demod_index] * freqs[demod_index]

    return f_ref


cdef complex_t _set_demodulation_phase(
    Py_ssize_t num_demod,
    complex_t[::1] zview,
    double[:, ::1] fmix_view,
    Py_ssize_t num_mixes,
    double[::1] phases,
    long long[::1] max_phase_indices
) nogil:
    cdef:
        Py_ssize_t demod_index, mix_index
        complex_t demod_amp = COMPLEX_0

        complex_t z1, z2
        double phi_max

        double* phi = <double*> calloc(num_mixes, sizeof(double))

    for demod_index in range(num_demod - 1):
        z1 = COMPLEX_0
        z2 = COMPLEX_0
        # max phase
        if in_index_array(max_phase_indices, demod_index):
            for mix_index in range(num_mixes):
                if fmix_view[mix_index][demod_index] < 0.0:
                    z1 += zview[mix_index]
                else:
                    z2 += zview[mix_index]

            phi_max = 0.5 * (carg(z2) - carg(z1))
            phases[demod_index] = phi_max

            for mix_index in range(num_mixes):
                phi[mix_index] -= phi_max * fmix_view[mix_index][demod_index]
        # user defined phase
        else:
            for mix_index in range(num_mixes):
                phi[mix_index] -= (
                    phases[demod_index] * fmix_view[mix_index][demod_index]
                )

    for mix_index in range(num_mixes):
        demod_amp += crotate(zview[mix_index], phi[mix_index])

    free(phi)

    return demod_amp


cdef complex_t _get_demodulation_signal(
    Py_ssize_t num_demod,
    complex_t demod_amp,
    double[::1] phases,
    long long[::1] max_phase_indices,
    double epsilon0_c,
    bint mode_is_network,
    int transfer
) nogil:
    cdef:
        complex_t z = demod_amp

    if not mode_is_network:
        if in_index_array(max_phase_indices, num_demod - 1):
            z = cabs(demod_amp)
        else:
            z = (
                creal(demod_amp) * cos(phases[num_demod - 1])
                + cimag(demod_amp) * sin(phases[num_demod - 1])
            )

    z *= 0.5**(num_demod - 1)

    if transfer == 2:
        z *= 2

    return z * epsilon0_c * 0.5


def ad_output(
    BaseSimulation DC, Py_ssize_t dc_node_id,
    const int[:, ::1] homs, object freq, int n, int m,
    const int[:, ::1] mask
):
    cdef:
        int ni, mi
        complex_t res = COMPLEX_0
        Py_ssize_t field_idx
        Py_ssize_t freq_idx = freq.index
        Py_ssize_t N = homs.shape[0]
        double epsilon0_c = DC.model._EPSILON0_C

    if DC.is_modal:
        if n == -1 and m == -1:
            for field_idx in range(N):
                ni = homs[field_idx][0]
                mi = homs[field_idx][1]

                if in_mask(ni, mi, mask):
                    continue

                res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        elif n == -1 and m != -1:
            for field_idx in range(N):
                if m == homs[field_idx][1]:
                    res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        elif n != -1 and m == -1:
            for field_idx in range(N):
                if n == homs[field_idx][0]:
                    res += DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

        else:
            if in_mask(n, m, mask):
                return res

            field_idx = field_index(n, m, homs)
            if field_idx == N:
                raise ValueError(f"Mode {n}{m} is not being modelled! Unable to "
                                 "detect the amplitude of this mode.")

            res = DC.get_DC_out_fast(dc_node_id, freq_idx, field_idx)

    else:
        res = DC.get_DC_out_fast(dc_node_id, freq_idx, 0)

    if DC.is_audio and freq.audio_order < 0:
        res = conj(res)

    return sqrt(0.5 * epsilon0_c) * res


cdef complex_t compute_amplitude(
    PDWorkspace ws,
    int *transfer,
    double f_ref=NAN
):
    cdef:
        complex_t amplitude = COMPLEX_0

        Py_ssize_t field_idx
        Py_ssize_t N = ws.homs.shape[0]
        int n, m
        bint mixed = False

    if not isnan(f_ref):
        mixed = True

    for field_idx in range(N):
        n = ws.homs[field_idx][0]
        m = ws.homs[field_idx][1]

        if in_mask(n, m, ws.mask):
            continue

        amplitude += compute_mode_amplitude(
                ws.DC,
                ws.AC,
                ws.dc_node_id,
                ws.ac_node_id,
                field_idx,
                field_idx,
                transfer,
                f_ref,
                mixed
        )

    return amplitude


cdef complex_t compute_amplitude_beats(
    PDWorkspace ws,
    int *transfer,
    double f_ref=NAN
):
    cdef:
        complex_t amplitude = COMPLEX_0

        Py_ssize_t N = ws.homs.shape[0]
        Py_ssize_t field_idx_outer, field_idx_inner
        int n1, m1, n2, m2
        double pd_factor
        bint mixed = False

    if ~isnan(f_ref):
        mixed = True

    for field_idx_outer in range(N):
        n1 = ws.homs[field_idx_outer][0]
        m1 = ws.homs[field_idx_outer][1]

        # TODO ddb : probably worth changing ws.mask to a list of included
        # mode indicies rather than checking all the time
        if in_mask(n1, m1, ws.mask):
            continue

        for field_idx_inner in range(N):
            n2 = ws.homs[field_idx_inner][0]
            m2 = ws.homs[field_idx_inner][1]

            pd_factor = ws.beat_factors [n1][m1][n2][m2]
            if pd_factor == 0.0:
                continue

            amplitude += compute_mode_amplitude(
                    ws.DC,
                    ws.AC,
                    ws.dc_node_id,
                    ws.ac_node_id,
                    field_idx_outer,
                    field_idx_inner,
                    transfer,
                    f_ref,
                    mixed
            ) * pd_factor

    return amplitude


cdef complex_t compute_mode_amplitude(
    BaseSimulation DC,
    BaseSimulation AC,
    Py_ssize_t dc_node_id,
    Py_ssize_t ac_node_id,
    Py_ssize_t field_idx_outer,
    Py_ssize_t field_idx_inner,
    int *transfer,
    double f_ref,
    bint mixed
) nogil:
    cdef:
        Py_ssize_t i, j

        complex_t inner, outer
        complex_t amplitude = COMPLEX_0

        frequency_info_t f1, f2

    for i in range(DC.num_frequencies):
        f1 = DC.frequency_info[i]
        outer = DC.get_DC_out_fast(dc_node_id, f1.index, field_idx_outer)
        for j in range(DC.num_frequencies):
            f2 = DC.frequency_info[j]
            if mixed:
                if not float_eq(f1.f - f2.f, f_ref):
                    continue
            else:
                if not float_eq(f1.f, f2.f):
                    continue

            transfer[0] |= 1
            inner = DC.get_DC_out_fast(dc_node_id, f2.index, field_idx_inner)
            amplitude += outer * conj(inner)

        if not mixed or AC is None:
            continue

        for j in range(AC.num_frequencies):
            f2 = AC.frequency_info[j]

            if not float_eq(f1.f - f2.f, f_ref):
                continue

            transfer[0] |= 2

            inner = AC.get_DC_out_fast(ac_node_id, f2.index, field_idx_inner)

            if f2.audio_order < 0:
                amplitude += outer * inner
            else:
                amplitude += outer * conj(inner)

    if AC is not None and mixed:
        for i in range(AC.num_frequencies):
            f1 = AC.frequency_info[i]
            outer = AC.get_DC_out_fast(ac_node_id, f1.index, field_idx_outer)
            if f1.audio_order < 0:
                outer = conj(outer)
            for j in range(DC.num_frequencies):
                f2 = DC.frequency_info[j]

                if not float_eq(f1.f - f2.f, f_ref):
                    continue

                transfer[0] |= 2

                inner = DC.get_DC_out_fast(dc_node_id, f2.index, field_idx_inner)

                amplitude += outer * conj(inner)

    return amplitude


cdef bint in_index_array(long long[::] indices, Py_ssize_t idx) nogil:
    cdef:
        Py_ssize_t i
        Py_ssize_t N = indices.shape[0]

    for i in range(N):
        if indices[i] == idx:
            return True

    return False
