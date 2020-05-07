"""Tests for parsing via the parse command and via a model."""

from ....util import models_equivalent


def test_direct_parse_is_the_same_as_parsing_via_an_empty_model(parser, model):
    """Test that parsing directly with :meth:`.parse` results in the same model as \
    :meth:`.Model.parse`."""
    script = """
    laser l0 P=1
    space s1 l0.p1 itm.p1
    mirror itm R=1-&itm.T T=&etm.T
    space scav itm.p2 etm.p1 L=1
    mirror etm R=1-&etm.T T=0.01 phi=&itm.phi

    pd pdcav itm.p1.o
    """

    direct_model = parser.parse(script)
    model.parse(script)

    assert models_equivalent(direct_model, model)
