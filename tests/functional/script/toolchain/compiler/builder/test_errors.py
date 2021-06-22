import pytest
from finesse.script.exceptions import KatScriptError
from finesse.symbols import OPERATORS, FUNCTIONS
from ......util import escape_full


@pytest.fixture
def fake_element_positional_args_cls(fake_element_cls):
    class FakeElementPositionalArgs(fake_element_cls):
        def __init__(self, name, a, b):
            pass

    return FakeElementPositionalArgs


@pytest.fixture
def fake_element_keyword_args_cls(fake_element_cls):
    class FakeElementKeywordArgs(fake_element_cls):
        def __init__(self, name, a=None, b=None):
            pass

    return FakeElementKeywordArgs


@pytest.fixture
def fake_element_mixed_args_cls(fake_element_cls):
    class FakeElementMixedArgs(fake_element_cls):
        def __init__(self, name, a, b, c, d=None):
            pass

    return FakeElementMixedArgs


@pytest.fixture
def fake_element_positional_args_adapter(
    fake_element_positional_args_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element_with_args",
        factory=fake_element_factory_cls(fake_element_positional_args_cls),
        setter=fake_element_setter_cls(fake_element_positional_args_cls),
        documenter=fake_element_documenter_cls(fake_element_positional_args_cls),
    )


@pytest.fixture
def fake_element_keyword_args_adapter(
    fake_element_keyword_args_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element_with_kwargs",
        factory=fake_element_factory_cls(fake_element_keyword_args_cls),
        setter=fake_element_setter_cls(fake_element_keyword_args_cls),
        documenter=fake_element_documenter_cls(fake_element_keyword_args_cls),
    )


@pytest.fixture
def fake_element_mixed_args_adapter(
    fake_element_mixed_args_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element_mixed",
        factory=fake_element_factory_cls(fake_element_mixed_args_cls),
        setter=fake_element_setter_cls(fake_element_mixed_args_cls),
        documenter=fake_element_documenter_cls(fake_element_mixed_args_cls),
    )


@pytest.fixture
def fake_command_positional_args_func():
    def fake_command_positional_args(a, b, c):
        pass

    return fake_command_positional_args


@pytest.fixture
def fake_command_keyword_args_func():
    def fake_command_keyword_args(a=None, b=None, c=None):
        pass

    return fake_command_keyword_args


@pytest.fixture
def fake_command_mixed_args_func():
    def fake_command_mixed_args(a, b, c, d=None):
        pass

    return fake_command_mixed_args


@pytest.fixture
def fake_command_positional_args_adapter(
    fake_command_positional_args_func,
    fake_command_adapter_cls,
    fake_command_setter_cls,
    fake_command_documenter_cls,
):
    return fake_command_adapter_cls(
        "fake_command_with_args",
        setter=fake_command_setter_cls(fake_command_positional_args_func),
        documenter=fake_command_documenter_cls(fake_command_positional_args_func),
    )


@pytest.fixture
def fake_command_keyword_args_adapter(
    fake_command_keyword_args_func,
    fake_command_adapter_cls,
    fake_command_setter_cls,
    fake_command_documenter_cls,
):
    return fake_command_adapter_cls(
        "fake_command_with_kwargs",
        setter=fake_command_setter_cls(fake_command_keyword_args_func),
        documenter=fake_command_documenter_cls(fake_command_keyword_args_func),
    )


@pytest.fixture
def fake_command_mixed_args_adapter(
    fake_command_mixed_args_func,
    fake_command_adapter_cls,
    fake_command_setter_cls,
    fake_command_documenter_cls,
):
    return fake_command_adapter_cls(
        "fake_command_mixed",
        setter=fake_command_setter_cls(fake_command_mixed_args_func),
        documenter=fake_command_documenter_cls(fake_command_mixed_args_func),
    )


@pytest.fixture
def spec(
    spec,
    fake_element_positional_args_adapter,
    fake_element_keyword_args_adapter,
    fake_element_mixed_args_adapter,
    fake_command_positional_args_adapter,
    fake_command_keyword_args_adapter,
    fake_command_mixed_args_adapter,
):
    spec.register_element(fake_element_positional_args_adapter)
    spec.register_element(fake_element_keyword_args_adapter)
    spec.register_element(fake_element_mixed_args_adapter)
    spec.register_command(fake_command_positional_args_adapter)
    spec.register_command(fake_command_keyword_args_adapter)
    spec.register_command(fake_command_mixed_args_adapter)
    # Have to use real Finesse operators here because the builder matches against
    # Finesse operations.
    spec.binary_operators["+"] = OPERATORS["__add__"]
    spec.unary_operators["-"] = FUNCTIONS["neg"]
    return spec


@pytest.mark.parametrize(
    "script,error",
    (
        ## Elements
        # The error handler should compensate for the `self` argument of the setters
        # that are not exposed in KatScript. We also consider the `name` parameter not
        # to be an "argument" in KatScript, so that gets dealt with too.
        # Element with positional arguments.
        (
            "fake_element_with_args myelement",
            "\nline 1: 'fake_element_with_args' missing 2 required positional arguments: 'a' and 'b'\n"
            "-->1: fake_element_with_args myelement\n"
            "                                       ^\n"
            "Syntax: fake_element_with_args name __args__",
        ),
        (
            "fake_element_with_args myelement 1",
            "\nline 1: 'fake_element_with_args' missing 1 required positional argument: 'b'\n"
            "-->1: fake_element_with_args myelement 1\n"
            "                                         ^\n"
            "Syntax: fake_element_with_args name __args__",
        ),
        # Element with positional and keyword arguments - no arguments.
        (
            "fake_element_mixed myelement",
            "\nline 1: 'fake_element_mixed' missing 3 required positional arguments: 'a', 'b', and 'c'\n"
            "-->1: fake_element_mixed myelement\n"
            "                                   ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        # Element with positional and keyword arguments - called by position.
        (
            "fake_element_mixed myelement 1",
            "\nline 1: 'fake_element_mixed' missing 2 required positional arguments: 'b' and 'c'\n"
            "-->1: fake_element_mixed myelement 1\n"
            "                                     ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        # Element with positional and keyword arguments - called by keyword.
        (
            "fake_element_mixed myelement a=1",
            "\nline 1: 'fake_element_mixed' missing 2 required positional arguments: 'b' and 'c'\n"
            "-->1: fake_element_mixed myelement a=1\n"
            "                                       ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        # Element with positional and keyword arguments - mixed call.
        (
            "fake_element_mixed myelement 1 b=2",
            "\nline 1: 'fake_element_mixed' missing 1 required positional argument: 'c'\n"
            "-->1: fake_element_mixed myelement 1 b=2\n"
            "                                         ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        ## Commands
        # The error handler should compensate for the `self` (for direct setters) or
        # `model` (for setter proxies) of the setter arguments that are not exposed in
        # KatScript.
        # Command with positional arguments.
        (
            "fake_command_with_args()",
            "\nline 1: 'fake_command_with_args' missing 3 required positional arguments: 'a', 'b', and 'c'\n"
            "-->1: fake_command_with_args()\n"
            "                             ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1)",
            "\nline 1: 'fake_command_with_args' missing 2 required positional arguments: 'b' and 'c'\n"
            "-->1: fake_command_with_args(1)\n"
            "                              ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1, 2)",
            "\nline 1: 'fake_command_with_args' missing 1 required positional argument: 'c'\n"
            "-->1: fake_command_with_args(1, 2)\n"
            "                                 ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        # Command with positional and keyword arguments - no arguments.
        (
            "fake_command_mixed()",
            "\nline 1: 'fake_command_mixed' missing 3 required positional arguments: 'a', 'b', and 'c'\n"
            "-->1: fake_command_mixed()\n"
            "                         ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        # Command with positional and keyword arguments - called by position.
        (
            "fake_command_mixed(1)",
            "\nline 1: 'fake_command_mixed' missing 2 required positional arguments: 'b' and 'c'\n"
            "-->1: fake_command_mixed(1)\n"
            "                          ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        (
            "fake_command_mixed(1, 2)",
            "\nline 1: 'fake_command_mixed' missing 1 required positional argument: 'c'\n"
            "-->1: fake_command_mixed(1, 2)\n"
            "                             ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        # Command with positional and keyword arguments - called by keyword.
        (
            "fake_command_mixed(a=1)",
            "\nline 1: 'fake_command_mixed' missing 2 required positional arguments: 'b' and 'c'\n"
            "-->1: fake_command_mixed(a=1)\n"
            "                            ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        (
            "fake_command_mixed(a=1, b=2)",
            "\nline 1: 'fake_command_mixed' missing 1 required positional argument: 'c'\n"
            "-->1: fake_command_mixed(a=1, b=2)\n"
            "                                 ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        # Command with positional and keyword arguments - mixed call.
        (
            "fake_command_mixed(1, b=2)",
            "\nline 1: 'fake_command_mixed' missing 1 required positional argument: 'c'\n"
            "-->1: fake_command_mixed(1, b=2)\n"
            "                               ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
    ),
)
def test_not_enough_arguments(compiler, script, error):
    with pytest.raises(KatScriptError, match=escape_full(error)):
        compiler.compile(script)


@pytest.mark.parametrize(
    "script,error",
    (
        ## Elements
        # Element with positional arguments.
        (
            "fake_element_with_args myelement 1 2 3",
            "\nline 1: 'fake_element_with_args' takes 2 positional arguments but 3 were given\n"
            "-->1: fake_element_with_args myelement 1 2 3\n"
            "                                           ^\n"
            "Syntax: fake_element_with_args name __args__",
        ),
        (
            "fake_element_with_args myelement 1 2 3 4",
            "\nline 1: 'fake_element_with_args' takes 2 positional arguments but 4 were given\n"
            "-->1: fake_element_with_args myelement 1 2 3 4\n"
            "                                           ^ ^\n"
            "Syntax: fake_element_with_args name __args__",
        ),
        # Element with keyword arguments.
        (
            "fake_element_with_kwargs myelement 1 2 3",
            "\nline 1: 'fake_element_with_kwargs' takes from 0 to 2 positional arguments but 3 were given\n"
            "-->1: fake_element_with_kwargs myelement 1 2 3\n"
            "                                             ^\n"
            "Syntax: fake_element_with_kwargs name __args__",
        ),
        (
            "fake_element_with_kwargs myelement 1 2 3 4",
            "\nline 1: 'fake_element_with_kwargs' takes from 0 to 2 positional arguments but 4 were given\n"
            "-->1: fake_element_with_kwargs myelement 1 2 3 4\n"
            "                                             ^ ^\n"
            "Syntax: fake_element_with_kwargs name __args__",
        ),
        # Element with positional and keyword arguments - called by position.
        (
            "fake_element_mixed myelement 1 2 3 4 5",
            "\nline 1: 'fake_element_mixed' takes from 3 to 4 positional arguments but 5 were given\n"
            "-->1: fake_element_mixed myelement 1 2 3 4 5\n"
            "                                           ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        (
            "fake_element_mixed myelement 1 2 3 4 5 6",
            "\nline 1: 'fake_element_mixed' takes from 3 to 4 positional arguments but 6 were given\n"
            "-->1: fake_element_mixed myelement 1 2 3 4 5 6\n"
            "                                           ^ ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        # Element with positional and keyword arguments - called by keyword.
        (
            "fake_element_mixed myelement a=1 b=2 c=3 d=4 e=5",
            "\nline 1: 'fake_element_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_element_mixed myelement a=1 b=2 c=3 d=4 e=5\n"
            "                                                   ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        (
            "fake_element_mixed myelement a=1 b=2 c=3 d=4 e=5 f=6",
            "\nline 1: 'fake_element_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_element_mixed myelement a=1 b=2 c=3 d=4 e=5 f=6\n"
            "                                                   ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        # Element with positional and keyword arguments - mixed call.
        (
            "fake_element_mixed myelement 1 2 3 d=4 e=5",
            "\nline 1: 'fake_element_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_element_mixed myelement 1 2 3 d=4 e=5\n"
            "                                             ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        (
            "fake_element_mixed myelement 1 2 3 d=4 e=5 f=6",
            "\nline 1: 'fake_element_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_element_mixed myelement 1 2 3 d=4 e=5 f=6\n"
            "                                             ^\n"
            "Syntax: fake_element_mixed name __args__",
        ),
        ## Commands
        # Command with positional arguments.
        (
            "fake_command_with_args(1, 2, 3, 4)",
            "\nline 1: 'fake_command_with_args' takes 3 positional arguments but 4 were given\n"
            "-->1: fake_command_with_args(1, 2, 3, 4)\n"
            "                                      ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1, 2, 3, 4, 5)",
            "\nline 1: 'fake_command_with_args' takes 3 positional arguments but 5 were given\n"
            "-->1: fake_command_with_args(1, 2, 3, 4, 5)\n"
            "                                      ^  ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        # Command with keyword arguments.
        (
            "fake_command_with_kwargs(1, 2, 3, 4)",
            "\nline 1: 'fake_command_with_kwargs' takes from 0 to 3 positional arguments but 4 were given\n"
            "-->1: fake_command_with_kwargs(1, 2, 3, 4)\n"
            "                                        ^\n"
            "Syntax: fake_command_with_kwargs(__args__)",
        ),
        (
            "fake_command_with_kwargs(1, 2, 3, 4, 5)",
            "\nline 1: 'fake_command_with_kwargs' takes from 0 to 3 positional arguments but 5 were given\n"
            "-->1: fake_command_with_kwargs(1, 2, 3, 4, 5)\n"
            "                                        ^  ^\n"
            "Syntax: fake_command_with_kwargs(__args__)",
        ),
        # Command with positional and keyword arguments - called by position.
        (
            "fake_command_mixed(1, 2, 3, 4, 5)",
            "\nline 1: 'fake_command_mixed' takes from 3 to 4 positional arguments but 5 were given\n"
            "-->1: fake_command_mixed(1, 2, 3, 4, 5)\n"
            "                                     ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        (
            "fake_command_mixed(1, 2, 3, 4, 5, 6)",
            "\nline 1: 'fake_command_mixed' takes from 3 to 4 positional arguments but 6 were given\n"
            "-->1: fake_command_mixed(1, 2, 3, 4, 5, 6)\n"
            "                                     ^  ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        # Command with positional and keyword arguments - called by keyword.
        (
            "fake_command_mixed(a=1, b=2, c=3, d=4, e=5)",
            "\nline 1: 'fake_command_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_command_mixed(a=1, b=2, c=3, d=4, e=5)\n"
            "                                             ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
        (
            "fake_command_mixed(a=1, b=2, c=3, d=4, e=5, f=6)",
            "\nline 1: 'fake_command_mixed' got an unexpected keyword argument 'e'\n"
            "-->1: fake_command_mixed(a=1, b=2, c=3, d=4, e=5, f=6)\n"
            "                                             ^\n"
            "Syntax: fake_command_mixed(__args__)",
        ),
    ),
)
def test_too_many_arguments(compiler, script, error):
    with pytest.raises(KatScriptError, match=escape_full(error)):
        compiler.compile(script)


@pytest.mark.parametrize(
    "script,error",
    (
        (
            "fake_command_with_args(1, 2, 3, a=1)",
            "\nline 1: 'fake_command_with_args' got multiple values for argument 'a'\n"
            "-->1: fake_command_with_args(1, 2, 3, a=1)\n"
            "                             ^          ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1, 2, 3, 4, a=1)",
            "\nline 1: 'fake_command_with_args' got multiple values for argument 'a'\n"
            "-->1: fake_command_with_args(1, 2, 3, 4, a=1)\n"
            "                             ^             ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1, 2, 3, 4, 5, a=1)",
            "\nline 1: 'fake_command_with_args' got multiple values for argument 'a'\n"
            "-->1: fake_command_with_args(1, 2, 3, 4, 5, a=1)\n"
            "                             ^                ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
        (
            "fake_command_with_args(1, 2, 3, a=1, b=2)",
            "\nline 1: 'fake_command_with_args' got multiple values for argument 'a'\n"
            "-->1: fake_command_with_args(1, 2, 3, a=1, b=2)\n"
            "                             ^          ^\n"
            "Syntax: fake_command_with_args(__args__)",
        ),
    ),
)
def test_duplicate_arguments(compiler, script, error):
    """Duplicate arguments are not allowed.

    Note: duplicate keyword arguments (i.e. multiple arguments specified with the same
    keyword) are tested in ../resolver/test_arguments.py as they are caught by the
    resolver, not builder.
    """
    with pytest.raises(KatScriptError, match=escape_full(error)):
        compiler.compile(script)
