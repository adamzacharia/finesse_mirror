# pylint: disable=no-member

import pytest
from finesse.parse import get_parser


@pytest.fixture
def parser():
    return get_parser()


@pytest.fixture
def legacy_parser():
    return get_parser(finesse2=True)
