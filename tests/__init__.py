"""Finesse tests."""

import numpy as np
from faker import Faker

FAKER_SEED = 314159
Faker.seed(FAKER_SEED)


# FIXME: ideally this shouldn't need to be a separate function, but rather part of :class:`.Cavity`
# as an __eq__ method. (See #67.)
def cavities_equal(cav_a, cav_b):
    """Check cavity equality.

    This is implemented here and not as `Cavity.__eq__` because `Cavity` must be hashable.
    """
    if not isinstance(cav_b, cav_a.__class__):
        # Don't attempt to compare against unrelated types.
        return NotImplemented

    return (
        cav_a.round_trip_length == cav_b.round_trip_length
        and cav_a.round_trip_gouy == cav_b.round_trip_gouy
        and cav_a.FSR == cav_b.FSR
        and cav_a.power == cav_b.power
        and cav_a.loss == cav_b.loss
        and cav_a.finesse == cav_b.finesse
        and cav_a.FWHM == cav_b.FWHM
        and cav_a.pole == cav_b.pole
        and cav_a.mode_separation == cav_b.mode_separation
        and cav_a.S == cav_b.S
        and np.all(cav_a.ABCDx == cav_b.ABCDx)
        and np.all(cav_a.ABCDy == cav_b.ABCDy)
        and cav_a.q == cav_b.q
        and cav_a.g == cav_b.g
    )
