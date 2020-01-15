"""
Physical constants module exposing a single named-tuple
which contains each of the constants values.

This tuple is imported in the top-level Finesse module - allowing
access to this structure with::

    from finesse import constants

    # get the speed of light for example
    c = constants.C_LIGHT

The table below lists all of the constants exposed in this module.

+-----------+------------------------------------+
| Name      | Description                        |
+===========+====================================+
| `C_LIGHT` | The speed of light in m/s.         |
+-----------+------------------------------------+
| `PI`      | Mathematical constant :math:`\pi`. |
+-----------+------------------------------------+

"""

cdef extern from "constants.h":
    long double _PI "PI"
    double _C_LIGHT "C_LIGHT"

from collections import namedtuple

values = namedtuple("Constants", "PI C_LIGHT")(_PI, _C_LIGHT)
