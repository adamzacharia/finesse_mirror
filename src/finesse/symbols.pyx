# cython: profile=True

from enum import Flag
from itertools import combinations
import warnings

import numpy as np

from finesse import constants

import operator
import logging


LOGGER = logging.getLogger(__name__)

MAKE_LOP = lambda name, opfn: lambda self, other: Operation(name, opfn, self, other)
MAKE_ROP = lambda name, opfn: lambda self, other: Operation(name, opfn, other, self)


# Supported operators.
OPERATORS = {
    "__add__": MAKE_LOP("+", operator.add),
    "__sub__": MAKE_LOP("-", operator.sub),
    "__mul__": MAKE_LOP("*", operator.mul),
    "__radd__": MAKE_ROP("+", operator.add),
    "__rsub__": MAKE_ROP("-", operator.sub),
    "__rmul__": MAKE_ROP("*", operator.mul),
    "__pow__": MAKE_LOP("**", operator.pow),
    "__truediv__": MAKE_LOP("/", operator.truediv),
    "__rtruediv__": MAKE_ROP("/", operator.truediv),
    "__floordiv__": MAKE_LOP("//", operator.floordiv),
    "__rfloordiv__": MAKE_ROP("//", operator.floordiv),
    "__matmul__": MAKE_LOP("@", operator.matmul),
}

# Built-in functions.
FUNCTIONS = {
    "abs": lambda x: Operation("abs", operator.abs, x),
    "neg": lambda x: Operation("neg", operator.neg, x),
    "pos": lambda x: Operation("pos", operator.pos, x),
    "conj": lambda x: Operation("conj", np.conj, x),
    "real": lambda x: Operation("real", np.real, x),
    "imag": lambda x: Operation("imag", np.imag, x),
    "exp": lambda x: Operation("exp", np.exp, x),
    "sin": lambda x: Operation("sin", np.sin, x),
    "arcsin": lambda x: Operation("arcsin", np.arcsin, x),
    "cos": lambda x: Operation("cos", np.cos, x),
    "arccos": lambda x: Operation("arccos", np.arccos, x),
    "tan": lambda x: Operation("tan", np.tan, x),
    "arctan2": lambda y, x: Operation("arctan2", np.arctan2, y, x),
    "sqrt": lambda x: Operation("sqrt", np.sqrt, x),
    "radians": lambda x: Operation("radians", np.radians, x),
    "degrees": lambda x: Operation("degrees", np.degrees, x),
}

op_repr = {
    operator.add: "({}+{})",
    operator.sub: "({}-{})",
    operator.mul: "{}*{}",
    operator.pow: "{}**{}",
    operator.truediv: "{}/{}",
    operator.floordiv: "{}//{}",
    operator.mod: "({}%{})",
    operator.matmul: "({}@{})",
    operator.neg: "-{}",
    operator.pos: "-{}",
    operator.abs: "|{}|",
    np.conj: "conj({})",
    np.sqrt: "sqrt({})",
}


def as_symbol(x):
    return x if isinstance(x, Symbol) else Constant(x)


def display(a):
    """
    For a given Symbol this method will return a human readable string
    representing the various operations it contains.

    Parameters
    ----------
    a : :class:`.Symbol`
        Symbol to print

    Returns
    -------
    String form of Symbol
    """
    if hasattr(a, "op"):
        # Check if operation has a predefined string format
        if a.op in op_repr:
            sop = op_repr[a.op]
        else:  # if not just treat it as a function
            sop = a.op.__name__ + "(" + ("{}," * len(a.args)).rstrip(",") + ")"

        sargs = (display(_) for _ in a.args)

        return sop.format(*sargs)
    elif hasattr(a, "name"):  # Anything with a name attribute just display that
        return a.name
    else:
        return str(a)


def evaluate(x):
    """Evaluates a symbol or N-dimensional array of symbols.

    Parameters
    ----------
    x : :class:`.Symbol` or array-like
        A symbolic expression or an array of symbolic expressions.

    Returns
    -------
    out : float, complex, :class:`numpy.ndarray`
        A single value for the evaluated expression if `x` is not
        array-like, otherwise an array of the evaluated expressions.
    """
    if hasattr(x, "__getitem__"):
        y = np.array(x, dtype=np.complex128)
        if not np.any(y.imag): # purely real symbols in array
            with warnings.catch_warnings():
                # suppress 'casting to float discards imag part' warning
                # as we know that all imag parts are zero here anyway
                warnings.simplefilter("ignore", category=np.ComplexWarning)
                y = np.array(y, dtype=np.float64)

        return y

    if isinstance(x, Symbol):
        return x.eval()


cdef construct_grids(dict kwargs):
    """Constructs N-dimensional meshgrids from the arguments
    provided.

    If a combination of parameters in the keyword-arguments are
    all of type :class:`numpy.ndarray`, then a meshgrid is formed
    from these arguments. The dictionary returned from this function
    contains the parameter names with updated values (i.e. grids).

    Note that for each combination, if any of the parameters in the
    combo are not :class:`numpy.ndarray` instances then the entry in
    the returned dictionary for these parameters is unchanged from
    the value passed in.

    Parameters
    ----------
    kwargs : keyword-arguments
        Parameters with their value(s).

    Returns
    -------
    formed : dict
        A new dictionary with updated values from `kwargs`, or just
        `kwargs` itself if the number of array-like values in `kwargs`
        is less than two.

    changed : bool
        Flag indicating whether any meshgrids were constructed.
    """

    cdef:
        bint changed = False  # were any meshgrids constructed?
        bint all_arrays
        int n_arrays = 0
        list combos
        dict values = {}

    for v in kwargs.values():
        if isinstance(v, np.ndarray):
            n_arrays += 1

    if n_arrays < 2:  # cannot form any meshgrids with fewer than 2 arrays
        return kwargs, changed

    combos = list(combinations(kwargs.items(), n_arrays))

    for kv_pairs in combos:
        ks = [kvp[0] for kvp in kv_pairs]  # parameter names
        vs = [kvp[1] for kvp in kv_pairs]  # parameter values

        all_arrays = True
        for v in vs:
            if not isinstance(v, np.ndarray):
                all_arrays = False
                break

        if all_arrays:
            vs = np.meshgrid(*vs)
            for k, v in zip(ks, vs):
                values[k] = v

            changed = True
        else:
            for k, v in zip(ks, vs):
                if k not in values:
                    values[k] = v

    return values, changed


class Symbol:
    __add__ = OPERATORS["__add__"]
    __sub__ = OPERATORS["__sub__"]
    __mul__ = OPERATORS["__mul__"]
    __radd__ = OPERATORS["__radd__"]
    __rsub__ = OPERATORS["__rsub__"]
    __rmul__ = OPERATORS["__rmul__"]
    __pow__ = OPERATORS["__pow__"]
    __truediv__ = OPERATORS["__truediv__"]
    __rtruediv__ = OPERATORS["__rtruediv__"]
    __floordiv__ = OPERATORS["__floordiv__"]
    __rfloordiv__ = OPERATORS["__rfloordiv__"]
    __matmul__ = OPERATORS["__matmul__"]

    __abs__ = FUNCTIONS["abs"]
    __neg__ = FUNCTIONS["neg"]
    __pos__ = FUNCTIONS["pos"]
    conjugate = FUNCTIONS["conj"]
    conj = FUNCTIONS["conj"]
    real = FUNCTIONS["real"]
    imag = FUNCTIONS["imag"]
    exp = FUNCTIONS["exp"]
    sin = FUNCTIONS["sin"]
    arcsin = FUNCTIONS["arcsin"]
    cos = FUNCTIONS["cos"]
    arccos = FUNCTIONS["arccos"]
    tan = FUNCTIONS["tan"]
    sqrt = FUNCTIONS["sqrt"]
    radians = FUNCTIONS["radians"]
    degrees = FUNCTIONS["degrees"]

    def __float__(self):
        return float(self.eval())

    def __complex__(self):
        return complex(self.eval())

    def __int__(self):
        return int(self.eval())

    @property
    def value(self):
        return self.eval()

    def __str__(self):
        return display(self)

    def __repr__(self):
        return display(self)

    @property
    def is_changing(self):
        """
        Returns True if one of the arguements of this symbolic object
        is varying whilst a :class:`` is running.
        """
        res = False

        if hasattr(self, "op"):
            res = any([_.is_changing for _ in self.args])
        elif hasattr(self, "parameter"):
            res = self.parameter.is_tunable or self.parameter.is_changing

        return res

    def parameters(self, memo=None):
        """
        Returns all the parameters that are present in this symbolic statement
        """
        if memo is None:
            memo = set()

        if hasattr(self, "op"):
            for _ in self.args:
                _.parameters(memo)
        elif hasattr(self, "parameter"):
            memo.add(self)

        return list(memo)

    def changing_parameters(self):
        p = np.array(self.parameters())
        return list(p[list(map(lambda x: x.is_changing, p))])


class Constant(Symbol):
    """
    Defines a constant symbol that can be used in symbolic math.

    Parameters
    ----------
    value : float, int
        Value of constant

    name : str, optional
        Name of the constant to use when printing
    """

    def __init__(self, value, name=None):
        self.__value = value
        self.__name = name

    def __str__(self):
        return self.__name or str(self.__value)

    def __eq__(self, obj):
        if isinstance(obj, Constant):
            return obj.value == self.value
        else:
            return False

    def eval(self, **kwargs):
        return self.__value

# Constants.
# NOTE: The keys here are used by the parser to recognise functions in kat script.
CONSTANTS = {
    "pi": Constant(constants.PI, name="π"),
    "c": Constant(constants.C_LIGHT, name="c"),
}


class Operation(Symbol):
    """
    This is a symbol to represent a mathematical operation. This could be
    a simple addition, or a more complicated multi-argument function.

    It supports creating new mathematical operations::

        import math
        import cmath

        cos   = lambda x: finesse.symbols.Operation("cos", math.cos, x)
        sin   = lambda x: finesse.symbols.Operation("sin", math.sin, x)
        atan2 = lambda y, x: finesse.symbols.Operation("atan2", math.atan2, y, x)

    Complex math can also be used::

        import numpy as np
        angle = lambda x: finesse.symbols.Operation("angle", np.angle, x)
        print(f"{angle(1+1j)} = {angle(1+1j).eval()}")

    The equality operator is overridden to provide a very basic
    symbolic equality test. It only tests whether two symbolic
    statements are *exactly* the same, e.g.:

        >>> y+x == y+x # True
        >>> y+x == x+y # False

    This could be fixed by making operators more

    Parameters
    ----------
    name : str
        The operation name. This is used for dumping operations to kat script.

    operation : callable
        The function to pass the arguments of this operation to.

    Other Parameters
    ----------------
    *args
        The arguments to pass to `operation` during a call.
    """

    def __init__(self, name, operation, *args):
        self.name = str(name)
        self.args = tuple(as_symbol(_) for _ in args)
        self.op = operation

    def eval(self, bint grids=False, **kwargs):
        """Evaluates the operation, substituting parameter values for those
        in `kwargs` if present.

        Parameters
        ----------
        grids : bool, optional; default: False
            Whether to construct meshgrids of multiple array-like parameter
            substitutions present in `kwargs`.
        """
        if grids:
            if "__grids_constructed" not in kwargs:
                formed, changed = construct_grids(kwargs)
                if changed:
                    kwargs.update(formed)
                    kwargs["__grids_constructed"] = True

        return self.op(*(_.eval(grids=grids, **kwargs) for _ in self.args))

    def __eq__(self, obj):
        if isinstance(obj, Operation):
            if self.op == obj.op:
                return all([a == b for a, b in zip(self.args, obj.args)])
            else:
                return False
        else:
            return False
