import finesse
import operator
import numpy as np
from functools import reduce
from itertools import permutations


def test_multiply_reordering():
    """Ensure multiplying 2,a,b in any order gives the same final result ordering."""
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    args = [2, a, b]
    for comb in permutations(args):
        assert reduce(operator.mul, comb) == 2 * a * b


def test_multiply_collect():
    a = finesse.symbols.Variable("a")
    args = [2, a, 4]
    for comb in permutations(args):
        assert reduce(operator.mul, comb) == 8 * a


def test_sum():
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    assert str(a + b) == "(a+b)"


def test_sub():
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    assert str(a - b) == "(a-b)"


def test_mul():
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    assert str(a * b) == "a*b"
    assert str(2 * a * b) == "2*a*b"


def test_numpy_fn():
    a = finesse.symbols.Variable("a")
    assert str(np.cos(a)) == "cos(a)"


def test_equality_sum():
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    args = [2, a, b]
    for comb in permutations(args):
        assert np.sum(args) == 2 + a + b


def test_equality_mul():
    a = finesse.symbols.Variable("a")
    b = finesse.symbols.Variable("b")
    args = [2, a, b]
    for comb in permutations(args):
        assert np.prod(args) == 2 * a * b
