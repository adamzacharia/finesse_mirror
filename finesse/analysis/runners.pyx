import logging

cimport numpy as np
import numpy as np
import cython

from finesse.simulations cimport BaseSimulation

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
    object solution,
    int locksteps,
    object pre_step,
    object post_step,
    bint need_matrix_solve=True,
):
    cdef:
        bint mask_this_point
        int lock_iter
        bint has_locks

    #assert(carrier.model == signal.model)

    has_locks = len(locks) > 0

    for idx in np.ndindex(out_shape):

        if pre_step is not None:
            pre_step.send((solution, carrier.model))

        # Update parameters being tuned by this xaxis
        for p, ax, i, offset in zip(params, axes, idx, offsets):
            p.value = ax[i] + offset

        if not need_matrix_solve:
            mask_this_point = carrier.modal_update()
            break
            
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

                mask_this_point = carrier.run() is None

                if not mask_this_point and signal is not None:
                    mask_this_point = signal.run() is None

                if mask_this_point:
                    LOGGER.error("Masking simulation outputs at index %s", idx)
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
            mask_this_point = carrier.run() is None

            if not mask_this_point and signal is not None:
                mask_this_point = signal.run() is None

        solution.update(idx, mask_this_point)

        if post_step is not None:
            post_step.send((solution, carrier.model))
