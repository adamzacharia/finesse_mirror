from finesse.components.matrixfill cimport ConnectorWorkspace, BaseCValues

cdef class SignalGeneratorValues(BaseCValues):
    cdef public:
        double amplitude
        double phase

cdef class SignalGeneratorWorkspace(ConnectorWorkspace):
    cdef public:
        SignalGeneratorValues v
        Py_ssize_t rhs_idx
        double scaling

cdef object c_siggen_fill_rhs(ConnectorWorkspace cws)
