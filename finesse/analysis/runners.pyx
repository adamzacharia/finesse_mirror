import logging

cimport numpy as np
import numpy as np
import cython
from libc.stdlib cimport free, malloc
from cpython.ref cimport PyObject

from finesse.element cimport Parameter
from finesse.simulations cimport BaseSimulation
from finesse.solutions.array import ArraySolution
from finesse.solutions.array cimport ArraySolution

LOGGER = logging.getLogger(__name__)

@cython.boundscheck(False)
@cython.wraparound(False)
@cython.initializedcheck(False)
def run_axes_scan(
        BaseSimulation carrier,
        BaseSimulation signal,
        tuple axes,
        tuple params,
        double[:] offsets,
        tuple out_shape,
        tuple locks,
        tuple cavities,
        ArraySolution solution,
        int locksteps,
        object pre_step,
        object post_step,
    ):
    cdef:
        int Np = len(params)
        int No = len(offsets)
        int Na = len(axes)
        int Nos = len(out_shape)
        int i, step
        np.ndarray[double, ndim=1, mode='c'] narr
        double** ptr_axes = NULL
        int* ptr_axes_len = NULL
        PyObject** ptr_params = NULL
        bint has_locks = len(locks) > 0
        bint mask_this_point = False
        list changing_cavs = []
        int[::1] IDX = np.zeros(Nos, dtype=np.int32)
        int Ntot

    if(not (Np == No == Na == Nos)):
        raise Exception("Param, offsets, axes, and out_shape lengths are not the same")

    try:
        # Can't have a memory view of typed ndarray apparently.
        # So here we check the axes are double c-continuous and
        # then save the double pointer
        ptr_axes = <double**> malloc(Na*sizeof(double*))
        if not ptr_axes:
            raise MemoryError()

        ptr_axes_len = <int*> malloc(Na * sizeof(int))
        if not ptr_axes_len:
            raise MemoryError()

        for i in range(Na):
            narr = <np.ndarray[double, ndim=1, mode='c']?> axes[i]
            if narr.size != out_shape[i]:
                raise Exception(f"Out shape[{i}]={out_shape[i]} is not the correct size for the axes[i]={narr.size}")

            ptr_axes[i] = &narr[0]
            ptr_axes_len[i] = narr.size

        # Then to get around some annoying python referencing and issues
        # with accessing cdefs of extension types in a memory view we
        # make an array of PyObjects
        ptr_params = <PyObject**> malloc(Np*sizeof(PyObject*))
        if not ptr_axes:
            raise MemoryError()
        for i in range(Np):
            ptr_params[i] = <PyObject*>(<Parameter?>params[i])

        if carrier.is_modal: # cache ABCD matrices
            for cav in cavities:
                # cav has changing params so cache on each loop iteration instead
                if cav.any_changing_params(geometric=True):
                    changing_cavs.append(cav)
                else:
                    cav.cache_numeric_ABCDs()

        Ntot = np.prod(out_shape)
        # Now iterate over the all the axes
        #for step in range(Ntot):
        #for idx in np.ndindex(*out_shape):
        for step in range(Ntot):
            for i in range(Np):
                # using IDX here as annoyingly tuple lookup for the params is slow
                # but using IDX for the solution.update is slower, so we use both...
                (<Parameter>ptr_params[i]).set_double_value(ptr_axes[i][IDX[i]] + offsets[i])

            # ------------------------------------------------------
            # PRE STEP
            # ------------------------------------------------------
            if pre_step is not None:
                pre_step.do(solution, carrier.model)

            if carrier.is_modal:
                for cav in changing_cavs:
                    cav.cache_numeric_ABCDs()
            # ------------------------------------------------------

            if has_locks:
                for lock in locks:
                    lock.reset()

                mask_this_point = False

                lock_iter = 0
                while lock_iter < locksteps:
                    if lock_iter: # always complete first iteration
                        if all(lock.locked for lock in locks): # all locks locked
                            break

                        # all locks initial only and we are past first step of axis sweep
                        if any(IDX) and all(lock.initial_only for lock in locks):
                            break

                    mask_this_point = carrier.run()

                    if not mask_this_point and signal is not None:
                        mask_this_point = signal.run()

                    if mask_this_point:
                        break

                    for lock in locks:
                        lock.run(IDX, lock_iter)

                    lock_iter += 1

                if lock_iter == locksteps:
                    LOGGER.warn(
                        "The following locks failed: %s",
                        [lock.name for lock in locks if not lock.locked]
                    )
            else:
                mask_this_point = carrier.run()

                if not mask_this_point and signal is not None:
                    mask_this_point = signal.run()

            # ------------------------------------------------------
            # POST STEP
            # ------------------------------------------------------
            if mask_this_point:
                LOGGER.error("Masking simulation outputs at index %s", IDX)

            solution.update(step, mask_this_point)

            if post_step is not None:
                post_step.do(solution, carrier.model)

            if carrier.is_modal:
                for cav in changing_cavs:
                    cav.clear_ABCD_cache()
            # ------------------------------------------------------

            # Increment the index vector
            for i in range(No):
                i = Nos-i-1
                IDX[i] += 1
                if IDX[i] >= ptr_axes_len[i]:
                    IDX[i] = 0
                else:
                    break

        # Clear some ABCD matrices at the end
        if carrier.is_modal:
            for cav in cavities:
                cav.clear_ABCD_cache()
    finally:
        if ptr_axes != NULL: free(ptr_axes)
        if ptr_axes_len != NULL: free(ptr_axes_len)
        if ptr_params != NULL: free(ptr_params)
