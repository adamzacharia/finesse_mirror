"""Test fixtures shared by all tests."""

import sys
from pathlib import Path
import pytest
from faker import Faker
import locale
import warnings


# Add the test root directory to the path so test scripts can import the testutil
# package directly.
sys.path.append(str(Path(__file__).parent))


# Register test utilities package assertion error rewriting.
pytest.register_assert_rewrite(
    "testutils.cli", "testutils.diff", "testutils.fuzzing", "testutils.text"
)


# Set up a repeatable Faker seed.
FAKER_SEED = 314159
Faker.seed(FAKER_SEED)


def pytest_addoption(parser):
    # Add an option to change the Hypothesis max_examples setting via the `pytest` CLI.
    parser.addoption(
        "--hypothesis-max-examples",
        action="store",
        default=None,
        help="set the Hypothesis max_examples setting",
    )


def pytest_runtest_teardown(item, nextitem):
    # check if the locale has changed
    curr_locale = locale.getlocale()

    if curr_locale is not pytest.expected_locale:
        warnings.warn(
            f"locale unexpectedly changed from {pytest.expected_locale} to {curr_locale}",
            RuntimeWarning,
        )

        # locale has changed, revert it back to the expected locale
        locale.setlocale(locale.LC_ALL, pytest.expected_locale)


def pytest_configure(config):
    # Set Hypothesis max_examples using what, if anything, was specified in the call to
    # the `pytest` CLI.
    hypothesis_max_examples = config.getoption("--hypothesis-max-examples")
    if hypothesis_max_examples is not None:
        import hypothesis

        hypothesis.settings.register_profile(
            "hypothesis-overridden", max_examples=int(hypothesis_max_examples)
        )

        hypothesis.settings.load_profile("hypothesis-overridden")

    # store the locale so it can be reset in case it is changed within a test
    pytest.expected_locale = locale.getlocale()


@pytest.fixture(autouse=True)
def test_setup_and_teardown():
    # Set up global state before, and clean up after, each test.
    from finesse.config import autoconfigure
    from finesse.datastore import invalidate

    # Reset to default configuration.
    autoconfigure()

    # Run the test.
    yield

    # Delete the global cache.
    invalidate()
