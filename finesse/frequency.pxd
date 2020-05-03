from finesse.simulations cimport BaseSimulation

cdef class Frequency:
    cdef:
        str __name
        bint __is_audio, __symbol_changing
        int __order
        int __carrier
        int __index
        object __symbol
        object __lambdified
        BaseSimulation __sim
        double __start_value
