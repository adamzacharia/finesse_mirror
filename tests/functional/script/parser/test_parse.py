"""Parsing tests."""

from tempfile import NamedTemporaryFile
import pytest
from ....util import assert_models_equivalent


@pytest.fixture
def model_kat_script():
    """Some uneventful kat model."""
    return """
    laser l0 P=1
    space s1 l0.p1 itm.p1
    mirror itm R=1-&itm.T T=&etm.T
    space scav itm.p2 etm.p1 L=1
    mirror etm R=1-&etm.T T=0.01 phi=&itm.phi

    pd pdcav itm.p1.o
    """


def test_parse_function_is_same_as_model_parse_method(parser, model, model_kat_script):
    """Test that parsing directly with :meth:`.parse` results in the same model as \
    :meth:`.Model.parse`."""
    direct_model = parser.parse(model_kat_script)
    model.parse(model_kat_script)

    assert_models_equivalent(direct_model, model)


def test_parse_is_same_as_parse_file(parser, model_kat_script):
    """Test that parsing a string with kat script is the same as via a file."""
    model_via_string = parser.parse(model_kat_script)

    with NamedTemporaryFile(mode="w+") as fp:
        fp.write(model_kat_script)
        fp.flush()
        model_via_file = parser.parse_file(fp.name)

    assert_models_equivalent(model_via_string, model_via_file)
