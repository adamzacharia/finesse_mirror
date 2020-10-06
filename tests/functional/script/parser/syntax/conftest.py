"""Parser unit test fixtures."""

from collections import namedtuple
import pytest
from finesse.script import KatParser
from finesse.script.parser import ModelParameterClosure


@pytest.fixture
def nobuild_parser(monkeypatch):
    """Fixture to patch the parser to return intermediate data instead of a built model.

    This mock applies a monkey patch to bypass the model building step in the parser and instead
    return the _KatYACC object used to compile the instruction list.
    """

    def mock_build(_self, parser, _model):
        return parser

    monkeypatch.setattr(KatParser, "_build", mock_build)

    def _get_statement(yacc, namespace="model", field="fakefield"):
        for _, statement in yacc.ast.nodes(data="statement"):
            if statement.namespace == namespace and statement.field == field:
                return statement

        raise ValueError(
            f"No statement with namespace '{namespace}' and field '{field}' found"
        )

    def get_args(yacc, replace_closures=True, **kwargs):
        """Convenience method to get args and kwargs from the YACC object."""
        statement = _get_statement(yacc, **kwargs)

        def recurse_closures(args, kwargs):
            # Substitute parameter and reference closures with strings.
            for index, value in enumerate(args):
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    args[index] = repr(value)

            for key, value in kwargs.items():
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    kwargs[key] = repr(value)

        if replace_closures:
            recurse_closures(statement.args, statement.kwargs)

        return statement.args, statement.kwargs

    def assert_first_arg_equals(yacc, expected, evaluate=False, **kwargs):
        args, _ = get_args(yacc, **kwargs)
        assert len(
            args
        ), "Parsed instruction must have at least one positional argument"

        value = args[0]

        if evaluate and hasattr(value, "eval"):
            value = value.eval()

        assert (
            value == expected
        ), f"{value} ({type(value)}) != {expected} ({type(expected)})"

    struct = namedtuple("MockParser", ["get_args", "assert_first_arg_equals"])
    return struct(get_args, assert_first_arg_equals)
