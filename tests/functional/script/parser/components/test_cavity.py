"""Test parsing of cavities."""


def test_cavity(parser):
    """Test that cavities parse correctly."""
    model = parser.parse(
        """
        l L0 P=1

        s s0 L0.p1 ITM.p1

        m ITM R=0.99 T=0.01 Rc=-10
        s CAV ITM.p2 ETM.p1 L=1
        m ETM R=0.99 T=0.01 Rc=10

        modes even 4

        cav FP ITM.p2.o
        """
    )

    assert model.FP.source == model.ITM.p2.o
