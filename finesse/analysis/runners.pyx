import logging

cimport numpy as np
import numpy as np
import cython

from finesse.simulations cimport BaseSimulation
from finesse.solutions.array import ArraySolution
from finesse.solutions.array cimport ArraySolution

LOGGER = logging.getLogger(__name__)

# TODO (sjr) convert the Lock class to Cython to reduce Py calls here
#            -> not trivial however as Lock inherits from ModelElement
#               so ModelElement needs to be cdef class too (might be tricky
#               as this class has some Python machinery which could be
#               difficult to convert)
def run_axes_scan(
    BaseSimulation carrier,
    BaseSimulation signal,
    tuple axes,
    tuple params,
    tuple offsets,
    tuple out_shape,
    tuple locks,
    tuple cavities,
    ArraySolution solution,
    int locksteps,
    object pre_step,
    object post_step,
):
    cdef:
        bint mask_this_point
        int lock_iter
        bint has_locks
        list changing_cavs = []

    has_locks = len(locks) > 0

    if carrier.is_modal: # cache ABCD matrices
        for cav in cavities:
            # cav has changing params so cache on each loop iteration instead
            if cav.any_changing_params(geometric=True):
                changing_cavs.append(cav)
            else:
                cav.cache_numeric_ABCDs()

    for idx in np.ndindex(*out_shape):

        if pre_step is not None:
            pre_step.do(solution, carrier.model)

        for cav in changing_cavs:
            cav.cache_numeric_ABCDs()

        # Update parameters being tuned by this xaxis
        for p, ax, i, offset in zip(params, axes, idx, offsets):
            p.value = ax[i] + offset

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
                    if all(lock.initial_only for lock in locks) and any(idx):
                        break

                mask_this_point = carrier.run()

                if not mask_this_point and signal is not None:
                    mask_this_point = signal.run()

                if mask_this_point:
                    break

                for lock in locks:
                    lock.run(idx, lock_iter)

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

        if mask_this_point:
            LOGGER.error("Masking simulation outputs at index %s", idx)

        solution.update(idx, mask_this_point)

        if post_step is not None:
            post_step.do(solution, carrier.model)

        for cav in changing_cavs:
            cav.clear_ABCD_cache()

    if carrier.is_modal:
        for cav in cavities:
            cav.clear_ABCD_cache()
