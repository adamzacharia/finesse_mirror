import finesse
import pytest
import numpy as np


@pytest.mark.parametrize(
    "z",
    [1+0j, 0+1j, 0.2+40j, 1e1+1e-14j]
)
def test_internals(z):
    assert(
        np.allclose(
            finesse.cymath.complex._test_carg(z),
            np.angle(z),
            rtol=1e-13, atol=1e-13
        )
    )
    assert(
        np.allclose(
            finesse.cymath.complex._test_cabs(z),
            np.abs(z),
            rtol=1e-13, atol=1e-13
        )
    )
    assert(
        np.allclose(
            finesse.cymath.complex._test_creal(z),
            np.real(z),
            rtol=1e-13, atol=1e-13
        )
    )
    assert(
        np.allclose(
            finesse.cymath.complex._test_cimag(z),
            np.imag(z),
            rtol=1e-13, atol=1e-13
        )
    )
    assert(
        np.allclose(
            finesse.cymath.complex._test_cexp(z),
            np.exp(z),
            rtol=1e-13, atol=1e-13
        )
    )
    assert(
        np.allclose(
            finesse.cymath.complex._test_conj(z),
            np.conj(z),
            rtol=1e-13, atol=1e-13
        )
    )