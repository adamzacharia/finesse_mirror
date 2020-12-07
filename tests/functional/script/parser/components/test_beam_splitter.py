"""Test parsing of beam splitters."""


def test_beam_splitter_with_rtl(parser):
    """Test that a beam splitter with R, T and L all set parses properly."""
    model = parser.parse("bs bs1 R=0.98 T=0.01 L=0.01")
    assert (model.bs1.R.value, model.bs1.T.value, model.bs1.L.value) == (
        0.98,
        0.01,
        0.01,
    )


def test_beam_splitter_with_rtl_expressions(parser):
    """Test that a beam splitter with R, T and L set as expressions parses properly."""
    model = parser.parse(
        """
        bs bs1 R=0.98 T=0.01 L=0.01
        bs bs2 R=1-(&bs1.T+&bs1.L) T=&bs1.T L=&bs1.L
        """
    )

    assert model.bs2.R.eval() == model.bs1.R.value
