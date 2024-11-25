from finesse.components.workspace import Connections
from finesse.cymath.complex cimport cexp, complex_t
from finesse.simulations.homsolver cimport HOMSolver


cdef extern from "constants.h":
    long double PI
    double C_LIGHT
    double DEG2RAD


cdef class SignalGeneratorValues(BaseCValues):
    def __init__(self, siggen):
        cdef Py_ssize_t i
        super().__init__(siggen)

        for i, parameter in enumerate(self.params):
            # This has to be done manually as we can't reflectively get the
            # pointer to "R" using the parameter name string, i.e. there is
            # no equivalent to getattr(mirror, "R") for a pointer in C/Cython
            if self.params[i] == "amplitude":
                self.amplitude = self.ptr[i]
            elif self.params[i] == "phase":
                self.phase = self.ptr[i]
            else:
                raise ValueError(f"Unknown parameter {self.params[i]} in {siggen}")

        assert self.amplitude is not NULL, "amplitude must be set"
        assert self.phase is not NULL, "phase must be set"

cdef class SignalGeneratorWorkspace(ConnectorWorkspace):
    def __init__(self, owner, sim):
        super().__init__(
            owner,
            sim,
            Connections(),
            Connections(),
            SignalGeneratorValues(owner)
        )
        self.cvalues = <SignalGeneratorValues>self.values


siggen_fill_rhs = FillFuncWrapper.make_from_ptr(c_siggen_fill_rhs)
cdef object c_siggen_fill_rhs(ConnectorWorkspace cws) :
    cdef:
        SignalGeneratorWorkspace ws = <SignalGeneratorWorkspace>cws
        HOMSolver signal = ws.sim.signal
        complex_t A

    A = (ws.cvalues.amplitude[0] * ws.scaling) * cexp(1j * ws.cvalues.phase[0] * DEG2RAD)
    signal.set_source_fast_2(ws.rhs_idx, A)
