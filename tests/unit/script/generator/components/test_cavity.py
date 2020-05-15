"""Kat script cavity component generator unit tests."""

import pytest
from finesse import Model
from finesse.components import Cavity, Beamsplitter


@pytest.fixture
def cavity_model():
    """Model with three mirrors, not yet grouped into a cavity."""
    model = Model()
    m1 = Beamsplitter("m1", T=1000e-6, L=0)
    m2 = Beamsplitter("m2", T=2000e-6, L=0)
    m3 = Beamsplitter("m3", T=3000e-6, L=0)
    model = Model()
    model.connect(m1.p1, m2.p2, L=6)
    model.connect(m2.p1, m3.p2, L=6)
    model.connect(m3.p1, m1.p2, L=6)
    return model


def test_cavity_canonical__default_params(generator, cavity_model):
    """Test dumped canonical kat script for cavities, with default parameters.

    Note that `via` is not shown because its default is None.
    """
    cavity = Cavity("cav1", cavity_model.m1.p1.o, via=cavity_model.m1.p2.i)
    cavity_model.add(cavity)
    assert generator.element_script(cavity) == [
        "cavity cav1 source=m1.p1.o via=m1.p2.i"
    ]


def test_cavity_canonical__default_params__full(generator, cavity_model):
    """Test dumped canonical kat script for cavities, with default parameters, in archival mode.

    Note that `via` is not shown because its default is None.
    """
    cavity = Cavity("cav1", cavity_model.m1.p1.o, via=cavity_model.m1.p2.i)
    cavity_model.add(cavity)
    assert generator.element_script(cavity, full=True) == [
        "cavity cav1 source=m1.p1.o via=m1.p2.i"
    ]
