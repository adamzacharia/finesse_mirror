import finesse
import pytest


# See issue 273
# related to multiple runs of simulations and resetting of the parameters and ABCD state

@pytest.fixture()
def model_cavity():
    IFO = finesse.Model()
    IFO.parse("""
    l L0 P=3
    s s0 L0.p1 ITM.p1
    m ITM T=7m L=37.5u Rc=-5580
    s LY ITM.p2 ETM.p1 L=10k
    m ETM T=6u L=37.5u Rc=5580
    var dummy 6000
    cav ARM ITM.p2
    """)
    return IFO.deepcopy()

@pytest.mark.parametrize('mirror', ('ETM', 'ITM'))
@pytest.mark.parametrize('direction', ('x', 'y'))
@pytest.mark.parametrize('node1', (1, 2))
@pytest.mark.parametrize('node2', (1, 2))
@pytest.mark.parametrize('dummy', (True, False))
def test_ABCDs_xaxis_reset(model_cavity, mirror, direction, node1, node2, dummy):
    if dummy:
        # use dummy variable to scan RoCs instead
        model_cavity.ETM.Rcx = model_cavity.dummy.value.ref
        model_cavity.parse("xaxis(dummy.value, lin, 5000, 9000, 1)")
    else:
        model_cavity.parse("xaxis(ETM.Rcx, lin, 5000, 9000, 1)")

    model_cavity.ETM.Rcy = model_cavity.ETM.Rcx.ref
    model_cavity.ITM.Rcx = -1 * model_cavity.ETM.Rcx.ref
    model_cavity.ITM.Rcy = -1 * model_cavity.ETM.Rcx.ref
    
    m1 = model_cavity.elements[mirror].ABCD(node1, node2, direction=direction).copy()
    model_cavity.run()         
    m2 = model_cavity.elements[mirror].ABCD(node1, node2, direction=direction).copy()
    assert((m1==m2).all())
    