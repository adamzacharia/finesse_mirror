"""Kat script generator test fixtures."""

import pytest
from finesse.script import KatParser, KatGenerator


@pytest.fixture(scope="package")
def parser():
    return KatParser()


@pytest.fixture(scope="package")
def generator():
    return KatGenerator()
