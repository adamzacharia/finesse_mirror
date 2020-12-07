"""Test parsing of mirrors."""


def test_mirror_with_rtl(parser):
    """Test that a mirror with R, T and L all set parses properly."""
    model = parser.parse("m m1 R=0.98 T=0.01 L=0.01")
    assert (model.m1.R.value, model.m1.T.value, model.m1.L.value) == (0.98, 0.01, 0.01)


def test_mirror_with_rtl_expressions(parser):
    """Test that a mirror with R, T and L set as expressions parses properly."""
    model = parser.parse(
        """
        m m1 R=0.98 T=0.01 L=0.01
        m m2 R=1-(&m1.T+&m1.L) T=&m1.T L=&m1.L
        """
    )

    assert model.m2.R.eval() == model.m1.R.value
