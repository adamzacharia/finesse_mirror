import abc
from itertools import combinations, permutations
from dataclasses import dataclass
from typing import Any
import pytest
from finesse.script import parse


def powerset_permutations(iterable):
    """([1,2]) --> (1,) (2,) (1,2) (2,1)

    https://stackoverflow.com/a/65303380/2251982
    """
    s = list(iterable)
    for r in range(1, len(s)):
        yield from combinations(s, r)
    yield from permutations(s)


@dataclass
class Arg:
    """Kat script argument value and expected parsed form."""

    param: str
    value: str
    expected: Any


# DON'T call this TestElement or similar or else pytest will try to run tests on this instance!
class ElementTest(metaclass=abc.ABCMeta):
    directive = None
    name = None
    params = {}

    def test_element(self, directive, name, args, kwargs, expected):
        model = parse(f"{directive} {name} {' '.join(arg for arg in args)}")

        for param, value in expected.items():
            parsed_value = model.reduce_get_attr(f"{name}.{param}")

            # Evaluate symbols.
            try:
                parsed_value = parsed_value.eval()
            except AttributeError:
                pass

            assert parsed_value == pytest.approx(value), f"{param} doesn't match"
