import numpy as np
from .util import Arg, ElementTest


class TestLens(ElementTest):
    directive = "lens"
    name = "lens1"
    _f = np.logspace(-10, 6, 10)
    params = [[Arg("f", str(x), float(x))] for x in list(-_f) + list(_f)]
