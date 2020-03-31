"""Parser fixture."""

import pytest
from finesse.parse import get_parser


@pytest.fixture
def parser():
    return get_parser()


@pytest.fixture
def legacy_parser():
    return get_parser(finesse2=True)


@pytest.fixture(
    params=(
        ("1", 1),
        ("31.425", 31.425),
        ("-1", -1),
        ("-64.132", -64.132),
        ("3e5", 3e5),
        ("5.3e6", 5.3e6),
        ("-5e7", -5e7),
        ("3.1e2", 3.1e2),
        ("4p", 4e-12),
        ("5.3u", 5.3e-6),
        ("6m", 6e-3),
        ("+7k", 7e3),
        ("8.5M", 8.5e6),
        ("4.1G", 4.1e9),
        ("9.999T", 9.999e12),
        ("+inf", float("+inf")),
    )
)
def test_numbers(request):
    """Numbers used to test parser."""
    return request.param
