import finesse
import operator
import numpy as np
from functools import reduce
from itertools import permutations
from finesse.symbols import expand, collect, coefficient_and_term, Constant, expand_pow


def test_multiply_reordering():
    """Ensure multiplying 2,a,b in any order gives the same final result ordering."""
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        args = [2, a, b]
        for comb in permutations(args):
            assert reduce(operator.mul, comb) == 2 * a * b


def test_multiply_collect():
    with finesse.symbols.simplification():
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
    assert str(a * b) == "(a*b)"
    assert str(2 * a * b) == "((2*a)*b)"


def test_numpy_fn():
    a = finesse.symbols.Variable("a")
    assert str(np.cos(a)) == "cos(a)"


def test_equality_sum():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        args = [2, a, b]
        for comb in permutations(args):
            assert np.sum(args) == 2 + a + b


def test_equality_mul():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        args = [2, a, b]
        for comb in permutations(args):
            assert np.prod(args) == 2 * a * b


def test_simplify():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        assert (
            3 / a - 2 * (4 * 1 / a - (-5 * 1 / a + 1.0))
        ).expand().collect() == 2 - 15 / a


def test_collect():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        assert collect(a * a) == a**2
        assert collect(a * a**-1) == 1
        assert collect(a - a) == 0
        assert collect(2 / a - 2 / a) == 0
        assert collect(-2 / a - 3 / a) == -5 / a
        assert collect(2 * 2 / a) == 4 / a
        assert collect(2 * (2 / a)) == 4 / a
        assert collect((1 + 2 / b) + (1 - 2 / b)) == 2
        assert collect(2 * a - a) == a
        assert collect(4 * a - 4 * a) == 0
        assert collect(-2 * a + a) == -a
        assert collect(a + a + 4) == 4 + 2 * a
        assert collect(a + 2 * a) == 3 * a
        assert collect(1.5 * a + 1.5 * a) == 3 * a
        assert collect(np.cos(a) + np.cos(a)) == 2 * np.cos(a)


def test_expand():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        assert -2 * a * b == -2 * a * b
        assert 2 * a * b == -2 * a * -b
        assert 2 * a * b == 2 * a * b
        assert a * 2 * b == 2 * a * b
        assert a * b * 2 == 2 * a * b
        assert expand(2 * a * (1 + b)) == 2 * a + 2 * a * b
        assert expand(2 * np.cos(a + b)) == 2 * np.cos(a + b)
        assert (
            expand(10 * np.cos(a) * (a + b)) == 10 * np.cos(a) * a + 10 * np.cos(a) * b
        )
        assert expand(3 * (1 + a) ** 2 * (2 + a) ** 2).collect() == (
            12 + 36 * a + 39 * (a) ** (2) + 18 * (a) ** (3) + 3 * (a) ** (4)
        )
        assert expand(2 / a - 6 / (3 * a)).collect() == 0


def test_expand_mul():
    from finesse.symbols import expand_mul

    a = finesse.symbols.Variable("a")
    # Shouldn't do anything to the expression here
    assert expand_mul(4 * a).args == [4, a]
    y = expand_mul(4 * a + a)
    assert y.args[0].args == [4, a]
    assert y.args[1] == a


def test_coefficient_and_term():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        b = finesse.symbols.Variable("b")
        assert coefficient_and_term(a) == (1, a)
        assert coefficient_and_term(2 * a) == (2, a)
        assert coefficient_and_term(a * b) == (1, a * b)
        assert coefficient_and_term(a + b) == (1, a + b)
        assert coefficient_and_term(Constant(3.3)) == (3.3, None)
        assert coefficient_and_term(np.cos(a)) == (1, np.cos(a))
        assert coefficient_and_term(3.3 * np.cos(a)) == (3.3, np.cos(a))


def test_expand_pow():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        assert expand_pow((2 * a) ** 2) == 4 * a**2
        assert (
            expand_pow(1 + (2 * a) ** 2 + 2 * (4 * a) ** 2).collect() == 1 + 36 * a**2
        )


def test_matrix_prods():
    from finesse.symbols import Matrix, Variable

    with finesse.symbols.simplification():
        A = Matrix("A")
        B = Matrix("B")
        a = Variable("a")
        assert (a * B * A * 2).args == [2, a, B, A]
        assert (a * B * A * 2 - 2 * a * B * A).collect() == 0


def test_nary_add_to_binary_add():
    from finesse.symbols import Variable, operator_add
    from operator import add

    a = Variable("a")
    b = Variable("b")
    c = Variable("c")

    with finesse.symbols.simplification():
        d = a + b + c

    assert d.op is operator_add
    assert d.args == [a, b, c]

    e = d.to_binary_add_mul()
    assert e.op is add
    assert e.args == [add(a, b), c]
    assert e.args[0].op is add
    assert e.args[0].args == [a, b]


def test_nary_mul_to_binary_add():
    from finesse.symbols import Variable, operator_mul
    from operator import mul

    a = Variable("a")
    b = Variable("b")
    c = Variable("c")

    with finesse.symbols.simplification():
        d = a * b * c

    assert d.op is operator_mul
    assert d.args == [a, b, c]

    e = d.to_binary_add_mul()
    assert e.op is mul
    assert e.args == [mul(a, b), c]
    assert e.args[0].op is mul
    assert e.args[0].args == [a, b]


def test_binary_to_nary_mul():
    from finesse.symbols import Variable, operator_mul
    from operator import mul

    a = Variable("a")
    b = Variable("b")
    c = Variable("c")
    d = a * b * c

    assert d.op is mul
    assert d.args == [mul(a, b), c]

    e = d.to_nary_add_mul()
    assert e.op is operator_mul
    assert e.args == [a, b, c]


def test_binary_to_nary_add():
    from finesse.symbols import Variable, operator_add
    from operator import add

    a = Variable("a")
    b = Variable("b")
    c = Variable("c")
    d = a + b + c

    assert d.op is add
    assert d.args == [add(a, b), c]

    e = d.to_nary_add_mul()
    assert e.op is operator_add
    assert e.args == [a, b, c]


def test_equality_add():
    from finesse.symbols import Variable

    a = Variable("a")
    b = Variable("b")
    c = Variable("c")
    d = a + 20 + b + c
    assert (d.value.collect() - 10).collect() == (10 + a + b + c)
    assert (d.value.collect() - 10).collect() == (10 + b + a + c)


def test_constant():
    y = Constant(1) + Constant(4)
    assert y == 5
    # should retain operator without simplification
    assert y.op == operator.add

    y = Constant(1) * Constant(4)
    assert y == 4
    assert y.op == operator.mul

    with finesse.symbols.simplification():
        # Results should be the same but more simplification
        # should happen, end up with a reduced constant
        y = Constant(1) + Constant(4)
        assert y == 5
        assert type(y) == Constant

        y = Constant(1) * Constant(4)
        assert y == 4
        assert type(y) == Constant


def test_named_constant_collect():
    pi = finesse.symbols.CONSTANTS["pi"]
    y = pi + pi
    assert y.collect() == 2 * pi


def test_nary_keep_named_constants_add():
    pi = finesse.symbols.CONSTANTS["pi"]
    y = 2 + pi + pi
    z = y.to_nary_add_mul()
    assert z.args == [2, pi, pi]


def test_nary_keep_named_constants_mul():
    pi = finesse.symbols.CONSTANTS["pi"]
    y = 2 * pi
    assert y.to_nary_add_mul() == 2 * pi


def test_nary_keep_named_constants_pow():
    pi = finesse.symbols.CONSTANTS["pi"]
    y = pi * 2 * pi
    assert y.to_nary_add_mul() == 2 * pi**2


def test_param_ref_equality():
    # issue 514
    model = finesse.script.parse("var test 1e-3")
    assert (model.test.value.ref == model.test.value.ref) is True
    assert (-model.test.value.ref == model.test.value.ref) is False
    assert (model.test.value.ref == -model.test.value.ref) is False
    assert (model.test.value.ref == -(-model.test.value.ref)) is True
    assert (-(-model.test.value.ref) == model.test.value.ref) is True


def test_function_arg_expand_collect():
    with finesse.symbols.simplification():
        a = finesse.symbols.Variable("a")
        assert np.cos(a + a).collect().args == [2 * a]
        assert np.cos(2 * (a + a)).collect().args == [4 * a]
        assert np.cos(2 * (a + a) - 4 * a).expand().collect() == 1
