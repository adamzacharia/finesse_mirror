from finesse.element cimport BaseCValues, ElementWorkspace


cdef class VariableValues(BaseCValues):
    cdef public:
        double _param


cdef class VariableWorkspace(ElementWorkspace):
    cdef:
        VariableValues vv
