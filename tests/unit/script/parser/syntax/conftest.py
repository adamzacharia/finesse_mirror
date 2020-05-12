"""Parser unit test fixtures."""

from collections import namedtuple
import pytest
from finesse.script import KatParser
from finesse.script.grammar import ModelParameterClosure, FunctionClosure


@pytest.fixture
def mock_parser_fakebuild(monkeypatch):
    """Fixture to return the parser YACC object rather than building a model.

    This mock is used to bypass the model building and instead return the _KatYACC object used to
    compile the instruction list.
    """

    def mock_build(_self, parser, _model):
        return parser

    monkeypatch.setattr(KatParser, "_build", mock_build)

    def get_args(yacc, namespace="model", field="fakefield", replace_closures=True):
        """Convenience method to get args and kwargs from the YACC object."""
        args, kwargs, _ = yacc.instructions[namespace][field]

        def recurse_closures(args, kwargs):
            # Substitute parameter and reference closures with strings.
            for index, value in enumerate(args):
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    args[index] = repr(value)
                elif isinstance(value, FunctionClosure):
                    # Call the function with a None model. This will fail on tests where the
                    # function refers to parameter values.
                    args[index] = value(None)

            for key, value in kwargs.items():
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    kwargs[key] = repr(value)
                elif isinstance(value, FunctionClosure):
                    # Call the function with a None model. This will fail on tests where the
                    # function refers to parameter values.
                    kwargs[key] = value(None)

        if replace_closures:
            recurse_closures(args, kwargs)

        return args, kwargs

    struct = namedtuple("MockParser", ["get_args"])
    return struct(get_args)
