from inspect import getfile
from pathlib import Path
import pytest
import numpy as np


@pytest.fixture
def refdata(request):
    """Fixture that loads reference data for the corresponding test.

    The data is returned as a numpy array, parsed using :meth:`numpy.genfromtxt`.
    """
    funcpath = Path(getfile(request.function))
    module = request.module.__name__
    function = request.function.__name__

    if function.startswith("test_"):
        function = function[5:]

    return np.genfromtxt(funcpath.parent / f"{module}_{function}.txt")
