cdef class Frequency:
    cdef:
        str __name
        bint __is_audio, __symbol_changing
        int __order
        int __carrier
        int __index
        object __symbol
        object __lambdified
        #BaseSimulation __sim
        double __start_value


cdef struct frequency_info:
    double f
    double f_car
    Py_ssize_t index
    Py_ssize_t audio_order
    Py_ssize_t audio_carrier_index
    Py_ssize_t audio_lower_index
    Py_ssize_t audio_upper_index


ctypedef frequency_info frequency_info_t


cdef class FrequencyContainer:
    cdef readonly:
        Py_ssize_t size
        tuple frequencies
    cdef:
        frequency_info_t* frequency_info