import pytest
from ......util import dedent_multiline


@pytest.fixture
def spec(
    spec,
    fake_element_adapter,
    fake_last_element_adapter,
    fake_command_adapter,
    fake_analysis_adapter,
    fake_binop_cls,
    fake_unop_cls,
):
    spec.register_element(fake_element_adapter)
    spec.register_element(fake_last_element_adapter)
    spec.register_command(fake_command_adapter)
    spec.register_analysis(fake_analysis_adapter)
    # Register some operators.
    spec.binary_operators["+"] = lambda a, b: fake_binop_cls("+", a, b)
    spec.binary_operators["-"] = lambda a, b: fake_binop_cls("-", a, b)
    spec.unary_operators["-"] = lambda a: fake_unop_cls("-", a)
    return spec


@pytest.mark.parametrize(
    "script,expected",
    (
        pytest.param(
            # el2 is a dependency to el1.
            dedent_multiline(
                """
                fake_element el1 &el2.a
                fake_element el2
                """
            ),
            ["kat.1", "kat.0"],
            id="dependency to another element",
        ),
        pytest.param(
            # el1 is a dependency to el2. el2 also contains a self-reference but this edge is not
            # added to the graph and is instead stored separately.
            dedent_multiline(
                """
                fake_element el1 1 2
                fake_element el2 &el1.a 1-&el2.a
                """
            ),
            ["kat.0", "kat.1"],
            id="dependency to another element and self",
        ),
        pytest.param(
            # The nested analysis should not appear in the dependency graph.
            dedent_multiline(
                """
                fake_analysis(fake_analysis())
                """
            ),
            ["kat.0"],
            id="nested dependency",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_analysis(param=-5000+&el1.a)
                fake_element el1 1e5
                """
            ),
            ["kat.1", "kat.0"],
            id="nested expression with dependency",
        ),
        pytest.param(
            dedent_multiline(
                """
                fake_element_last el1
                fake_element el2 1e5
                """
            ),
            ["kat.1", "kat.0"],
            id="directive with `build_last` flag",
        ),
    ),
)
def test_build_order(compiler, script, expected):
    compiler.compile(script)
    assert compiler._build_order == expected
