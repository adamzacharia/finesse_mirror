"""Generation tests."""

from tempfile import NamedTemporaryFile
import pytest
from finesse.components import Laser, Mirror
from finesse.detectors import PowerDetector


@pytest.fixture
def model_to_dump(model):
    """Some uneventful model."""
    model.chain(
        Laser("l0"), 1, Mirror("itm", R=0.99, T=0.01), 1, Mirror("etm", R=0.99, T=0.01),
    )

    model.add(PowerDetector("pd", model.itm.p1.o))

    return model


def test_unparse_function_is_same_as_model_unparse_method(generator, model_to_dump):
    """Test that unparsing directly with :meth:`.unparse` results in the same script as \
    :meth:`.Model.unparse`."""
    direct_script = generator.dump(model_to_dump, full=True, include_meta=False)
    via_model_script = model_to_dump.unparse(full=True, include_meta=False)

    assert direct_script == via_model_script


def test_unparse_is_same_as_unparse_file(generator, model_to_dump):
    """Test that unparsing to string is the same as the string in a file when unparsing to a \
    file."""
    direct_script = generator.dump(model_to_dump, full=True, include_meta=False)

    with NamedTemporaryFile(mode="w+") as fp:
        generator.dump_file(fp.name, model_to_dump, full=True, include_meta=False)
        fp.flush()

        via_file_script = fp.read()

    assert direct_script == via_file_script
