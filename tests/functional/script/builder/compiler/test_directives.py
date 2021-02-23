# Can remove once Finesse requires at least Python 3.9.
from __future__ import annotations

import pytest
from ...util import dedent_multiline


class FakeModelParam:
    def __init__(self, name, value):
        self.name = name
        self.value = value

    @property
    def ref(self):
        return self.value

    def eval(self):
        try:
            return self.value.eval()
        except AttributeError:
            return self.value

    def __eq__(self, other):
        return self.eval() == other.eval()


class FakeElement:
    def __init__(self, name, a=None, b=None):
        self.name = name
        self.a = FakeModelParam("a", a)
        self.b = FakeModelParam("a", b)

    def __eq__(self, other):
        return self.name == other.name and self.a == other.a and self.b == other.b

    def __hash__(self):
        return hash((self.name, self.a.value, self.b.value))


def myfunc(model, *args, **kwargs):
    # Convert kwarg dict into items tuple so it's hashable.
    model.semaphores.append((args, tuple(kwargs.items())))


@pytest.fixture
def builder(builder):
    builder.spec.register_element(("fake_element",), FakeElement)

    builder.spec.register_command(
        "fake_command", myfunc, {"singular": False, "callspec": {"exclude": []}}
    )

    builder.spec.binary_operators["-"] = lambda a, b: a - b

    return builder


@pytest.mark.parametrize(
    "script,element",
    (
        pytest.param(
            "fake_element myelement 1",
            FakeElement("myelement", 1),
            id="element with arg",
        ),
        pytest.param(
            "fake_element myelement a=1",
            FakeElement("myelement", 1),
            id="element with kwarg",
        ),
    ),
)
def test_element(model_matcher, script, element):
    model_matcher(script, [element], [])


@pytest.mark.parametrize(
    "script,elements",
    (
        pytest.param(
            dedent_multiline(
                """
                fake_element myelement1 1
                fake_element myelement2 1-&myelement1.a
                """
            ),
            [FakeElement("myelement1", 1), FakeElement("myelement2", 0)],
        ),
    ),
)
def test_argument_reference(model_matcher, script, elements):
    model_matcher(script, elements, [])


@pytest.mark.xfail(reason="self-referencing not implemented yet")
@pytest.mark.parametrize(
    "script,element",
    (
        pytest.param(
            "fake_element myelement 1 1-&myelement.a",
            FakeElement("myelement", 1),
            id="element with arg self-reference to arg",
        ),
        pytest.param(
            "fake_element myelement 1 b=1-&myelement.a",
            FakeElement("myelement", 1),
            id="element with kwarg self-reference to arg",
        ),
        pytest.param(
            "fake_element myelement a=1 b=1-&myelement.a",
            FakeElement("myelement", 1),
            id="element with kwarg self-reference to kwarg",
        ),
    ),
)
def test_self_referencing_element(model_matcher, script, element):
    model_matcher(script, [element], [])


@pytest.mark.parametrize(
    "script,semaphore",
    (pytest.param("fake_command(1, 2, c=3)", ((1, 2), (("c", 3),)), id="command"),),
)
def test_function(model_matcher, script, semaphore):
    model_matcher(script, [], [semaphore])


@pytest.mark.parametrize(
    "script,elements,semaphores",
    (
        pytest.param(
            dedent_multiline(
                """
                fake_element myelement1 1
                fake_element myelement2 2
                fake_command(1, 2, c=3)
                fake_element myelement3 3
                fake_command(4, 5, d=6)
                """
            ),
            [
                FakeElement("myelement1", 1),
                FakeElement("myelement2", 2),
                FakeElement("myelement3", 3),
            ],
            [((1, 2), (("c", 3),)), ((4, 5), (("d", 6),))],
            id="elements and functions",
        ),
    ),
)
def test_script(model_matcher, script, elements, semaphores):
    model_matcher(script, elements, semaphores)
