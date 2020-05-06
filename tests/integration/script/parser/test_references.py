"""Kat file parser namespace syntax tests."""

import pytest


@pytest.fixture
def references():
    import finesse

    kat = finesse.Model()
    kat.parse(
        """
    l L0 P=1
    s s1 L0.p1 ITM.p1
    m ITM R=1-&ITM.T T=0.01
    s sCAV ITM.p2 ETM.p1 L=1
    m ETM R=1 T=0 phi=&ITM.phi
    """
    )

    return kat


def test_references(references):
    assert references.ITM.R.eval() == 1 - references.ITM.T.value
    assert references.ETM.phi.value == references.ITM.phi.ref


def test_run(references):
    references.run()
