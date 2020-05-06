import pytest


@pytest.fixture
def references():
    import finesse

    kat = finesse.Model()
    kat.parse(
        """
    pd P ITM.p1.o

    l L0 P=1
    s s1 L0.p1 ITM.p1
    m ITM R=1-&ITM.T T=&ETM.T
    s sCAV ITM.p2 ETM.p1 L=1
    m ETM R=1-&ETM.T T=0.01 phi=&ITM.phi
    """
    )

    return kat


def test_references(references):
    assert references.ITM.R.eval() == 1 - references.ITM.T.eval()
    assert references.ETM.phi.value == references.ITM.phi.ref


def test_first_run(references):
    references.run()


@pytest.fixture
def second_parse(references):
    references.parse("xaxis L0.P lin 0 100 10")
    return references


def test_second_parse_run(second_parse):
    second_parse.run()
