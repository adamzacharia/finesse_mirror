import re
import pytest
from finesse.environment import show_tracebacks
from finesse.exceptions import FinesseException


@pytest.fixture
def finesse_exception():
    """A function that throws a :class:`.FinesseException`."""

    def excfunc():
        raise FinesseException("__test__")

    return excfunc


@pytest.mark.parametrize(
    "tracebacks,error",
    (
        (True, "\n__test__"),
        (False, ("\t(use finesse.tb() to see the full traceback)\n" "__test__")),
    ),
)
def test_show_traceback(finesse_exception, tracebacks, error):
    show_tracebacks(tracebacks)
    with pytest.raises(FinesseException, match=re.escape(error)):
        finesse_exception()
