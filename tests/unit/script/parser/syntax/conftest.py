"""Parser unit test fixtures."""

from collections import namedtuple
import pytest
from finesse.script import KatParser


@pytest.fixture
def mock_parser_fakebuild(monkeypatch):
    """Fixture to return the parser YACC object rather than building a model.

    This mock is used to bypass the model building and instead return the _KatYACC object used to
    compile the instruction list.
    """

    def mock_build(_self, parser, _model):
        return parser

    monkeypatch.setattr(KatParser, "_build", mock_build)

    def get_args(yacc, namespace="model", field="fakefield"):
        """Convenience method to get args and kwargs from the YACC object."""
        args, kwargs, _ = yacc.instructions[namespace][field]
        return args, kwargs

    struct = namedtuple("MockParser", ["get_args"])
    return struct(get_args)
