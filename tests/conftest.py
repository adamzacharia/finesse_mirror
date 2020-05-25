"""Test fixtures shared by all tests."""

import pytest
from finesse import Model
from finesse.script import KatParser, LegacyKatParser, KatGenerator
from finesse.script.spec import KatSpec


def pytest_addoption(parser):
    # Add an option to change the Hypothesis max_examples setting.
    parser.addoption(
        "--hypothesis-max-examples",
        action="store",
        default=None,
        help="set the Hypothesis max_examples setting",
    )


def pytest_configure(config):
    # Set Hypothesis max_examples.
    hypothesis_max_examples = config.getoption("--hypothesis-max-examples")
    if hypothesis_max_examples is not None:
        import hypothesis

        hypothesis.settings.register_profile(
            "hypothesis-overridden", max_examples=int(hypothesis_max_examples)
        )

        hypothesis.settings.load_profile("hypothesis-overridden")


@pytest.fixture
def model():
    """Fixture for constructing an empty model."""
    return Model()


@pytest.fixture(scope="module")
def parser():
    """Kat parser object."""
    return KatParser()


@pytest.fixture
def legacy_parser():
    """Kat legacy parser object."""
    return LegacyKatParser()


@pytest.fixture(scope="module")
def generator():
    """Kat generator object."""
    return KatGenerator()


@pytest.fixture
def mock_katspec_instance():
    """Fixture to return a unique (non-singleton) KatSpec instance.

    This resets the singleton instance dict after yielding the spec object.
    """
    KatSpec._instances = {}
    yield KatSpec()
    KatSpec._instances = {}
