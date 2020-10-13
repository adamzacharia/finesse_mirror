"""Parser unit test fixtures."""

import pytest
from finesse.script import KatParser
from finesse.script.spec import CommandAdapter
from finesse.script.parser import ModelParameterClosure


@pytest.fixture
def syntax_parser(monkeypatch, parser, mock_katspec_instance):
    """Mock parser that doesn't build the model and provides a special AST reader in return."""

    class FakefieldAdapter(CommandAdapter):
        def __init__(self):
            super().__init__(
                "fakefield", object, singular=True, named=False, callspec={},
            )

        def apply(self, model, statement):
            pass

    class ASTReader:
        def __init__(self, ast):
            self.ast = ast

        def __getitem__(self, node_name):
            statement = self.ast.nodes[node_name]["statement"]
            self._recurse_closures(statement.args, statement.kwargs)

            return statement

        def _recurse_closures(self, args, kwargs):
            # Substitute parameter and reference closures with strings for easy testing.
            for index, value in enumerate(args):
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    self._recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    args[index] = repr(value)

            for key, value in kwargs.items():
                if isinstance(value, tuple):
                    # This is an action; value is (action_name, (args, kwargs)).
                    # Resolve nested args/kwargs.
                    self._recurse_closures(*value[1])
                elif isinstance(value, ModelParameterClosure):
                    kwargs[key] = repr(value)

    # Add a "fakefield" element to the spec.
    mock_katspec_instance.register_fixed_field_adapter("model", FakefieldAdapter())

    # Patch the builder to just return the parser AST.
    monkeypatch.setattr(
        KatParser, "_build", lambda _self, parser, _model: ASTReader(parser.ast)
    )

    return parser
