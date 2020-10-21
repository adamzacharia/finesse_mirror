# cython: profile=True
"""
The fundamental elements of a Finesse model - including parameters,
symbols and operations.
"""

cimport cython

from libc.stdlib cimport free, calloc
from libc.string cimport strcmp, memcpy

from cpython.ref cimport Py_XINCREF, Py_XDECREF

from collections import defaultdict
from enum import Flag, auto
from itertools import combinations
import numbers
import warnings
import weakref

import numpy as np

from finesse import constants

from finesse.exceptions import ComponentNotConnected, ParameterLocked
from finesse.utilities import check_name
from copy import deepcopy

import operator
import logging
import regex as re

c_reference = re.compile(r"([a-zA-Z][a-zA-Z0-9_]*).([a-zA-Z][a-zA-Z0-9_]*)")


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
    np.sqrt: "√({})",
}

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


class Operation(Symbol):
    """
    This is a symbol to represent a mathematical operation. This could be
    a simple addition, or a more complicated multi-argument function.

    It supports creating new mathematical operations::

        import math
        import cmath

        cos   = lambda x: finesse.element.Operation("cos", math.cos, x)
        sin   = lambda x: finesse.element.Operation("sin", math.sin, x)
        atan2 = lambda y, x: finesse.element.Operation("atan2", math.atan2, y, x)

    Complex math can also be used::

        import numpy as np
        angle = lambda x: finesse.element.Operation("angle", np.angle, x)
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


class ParameterRef(Symbol):
    """
    A symbolic instance of a parameter in the model. A parameter
    is owned by some model element, which can be used to connect
    its value to other aspects of the simulation.
    """

    def __init__(self, param):
        self.__param = weakref.ref(param)
        self.__name = f"{self.owner.name}.{self.parameter.name}"

    @property
    def parameter(self):
        return self.__param()

    @property
    def name(self):
        return self.__name

    @property
    def owner(self):
        return self.parameter.component

    def __eq__(self, obj):
        if isinstance(obj, ParameterRef):
            if obj.parameter is self.parameter:
                return True
        elif isinstance(obj, Parameter):
            if obj is self.parameter:
                return True

    def __hash__(self):
        return hash(self.parameter)

    def __deepcopy__(self, memo):
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result
        result.__dict__.update(deepcopy(self.__dict__, memo))
        owner_id = id(self.parameter.owner)
        new_model = memo.get(id(self.parameter.owner._model))

        # We need to update this reference later on
        # This will be called when the port property
        # is accessed. When this happens we'll peak back
        # at the memo once it has been filled and get
        # the new port reference. After this the refcount
        # for this function should goto zero and be garbage
        # collected
        def update_later():
            result.__param = weakref.ref(
                getattr(memo[owner_id], self.parameter.name)
            )

        result.__param = update_later  # just in case something calls this weakref in the meantime
        new_model.after_deepcopy.append(update_later)

        return result

    def eval(self, keep_changing_symbols=False, subs=None, **kwargs):
        #print(self)
        kw_name = self.name.replace(".", "_")
        kw_value = kwargs.get(kw_name)
        if kw_value is not None:
            return kw_value

        p = self.parameter

        if keep_changing_symbols and p.is_changing:
            return self
        if subs is not None and self in subs:
            return subs[self]
        if hasattr(p.value, "eval"):
            return p.value.eval()
        return p.value


# Constants.
# NOTE: The keys here are used by the parser to recognise functions in kat script.
CONSTANTS = {
    "pi": Constant(constants.PI, name="π"),
    "c": Constant(constants.C_LIGHT, name="c"),
}


def as_symbol(x):
    return x if isinstance(x, Symbol) else Constant(x)


cdef class Parameter:
    def __init__(self, name, description, value, units, flag, component):
        self.__value = value
        self.__units = units
        self.__name = name
        self.__full_name = f"{component.name}.{name}"
        self.__description = description
        self.__component = weakref.ref(component)
        self.__component_type = type(component)
        self._locked = False
        self.__rebuild_flag = flag
        self.__is_tunable = False
        self.__update_state()
        self.__validator = fn = ModelElement._validators[self.__component_type][self.name]
        self.__post_setter = ModelElement._post_setters[self.__component_type][self.name]
        self.__resolving = False

    cdef __cdeepcopy__(self, Parameter new, dict memo):
        new.__units = self.__units
        new.__name = self.__name
        new.__full_name = self.__full_name
        new.__description = self.__description
        new._locked = self._locked
        new.__is_tunable = self.__is_tunable
        new.state = self.state
        new.__rebuild_flag = self.__rebuild_flag
        new.__value = deepcopy(self.__value, memo)
        new.__component_type = self.__component_type
        new.__validator = self.__validator
        new.__post_setter = self.__post_setter

    def __deepcopy__(self, memo):
        new = Parameter.__new__(Parameter)
        memo[id(self)] = new
        self.__cdeepcopy__(new, memo)

        # Manually update the weakrefs to be correct
        id_component = id(self.component)

        if id_component not in memo:
            # We need to update this reference later on
            # This will be called when the port property
            # is accessed. When this happens we'll peak back
            # at the memo once it has been filled and get
            # the new port reference. After this the refcount
            # for this function should goto zero and be garbage
            # collected
            def update_later():
                new.__component = weakref.ref(memo[id(self.component)])

            new.__component = update_later  # just in case something calls
            # this weakref in the meantime
            memo[id(self.__component()._model)].after_deepcopy.append(update_later)
        else:
            new.__component = weakref.ref(memo[id(self.component)])

        return new

    cdef __update_state(self):
        if isinstance(self.__value, (float, int)):
            self.state = ParameterState.Numeric
        elif self.__value is None:
            self.state = ParameterState.NONE
        elif isinstance(self.__value, Symbol):
            self.state = ParameterState.Symbolic
        elif callable(self.__value):
            self.state = ParameterState.Unresolved
        else:
            raise Exception(f"Unexpected input '{self.__value}'")

    @property
    def rebuild(self):
        return self.__rebuild_flag

    @property
    def full_name(self):
        return self.__full_name

    @property
    def description(self):
        return self.__description

    @property
    def ref(self):
        return ParameterRef(self)

    @property
    def is_changing(self):
        if self.state == ParameterState.Symbolic:
            return self.value.is_changing
        else:
            return self.__is_tunable

    @property
    def is_tunable(self):
        return self.__is_tunable

    @is_tunable.setter
    def is_tunable(self, bint value):
        if self._locked:
            raise ParameterLocked()
        if self.state == ParameterState.Symbolic:
            raise Exception(
                f"Tunable state of {repr(self)} cannot be set to True when its value is symbolic."
            )

        self.__is_tunable = value

    def resolve(self):
        self.__resolving = True

        if callable(self.value):
            self.value = self.value(self.component._model)

        self.__resolving = False
        self.__update_state()

    def lambdify(self, *args):
        """Returns a lambda function that returns the value of this parameter.

        Parameters in a symbolic function can be kept as variables by passing
        the Parameter object as optional arguments. The returned lambda function
        will then have len(args) arguments - effectively subsituting values at
        call time.
        """
        if self.state == ParameterState.Symbolic:
            refs = {**self.component._model.elements, **FUNCTIONS}
            sym_str = str(self.value)
            ARGS = []
            for i, arg in enumerate(args):
                ARGS.append(arg.full_name.replace('.','__'))
                sym_str = c_reference.sub(ARGS[-1], sym_str)

            return eval(f"lambda {','.join(ARGS)}: {sym_str}", refs)
        else:
            # if len(args) > 0:
            #     raise Exception("Can't specify symbolic arguments to lambdify if this parameter isn't symbolic.")
            return lambda *x: self.value

    def eval(self, bint keep_changing_symbols=False):
        """
        Evaluates the value of this parameter. If the parameter
        is dependant on some symbolic statement this will evaluate
        that. If it is not the value itself is returned. This method
        should be used when filling in matrices for computing solutions
        of a model.
        """
        if self.state == ParameterState.Unresolved:
            self.resolve()

        if self.state == ParameterState.Symbolic:
            y = self.value.eval(keep_changing_symbols=keep_changing_symbols)
            if self.__validator is None:
                return y
            else:
                return self.__validator(self.owner, y)

        else:
            return self.value

    cdef _get_value(self):
        return self.__value

    @property
    def value(self):
        return self._get_value()

    cdef void _set_value(self, value):
        cdef bint is_symbol = isinstance(value, Symbol)

        setting_fn = ModelElement._setters[type(self.owner)][self.name]
        if setting_fn is not None and not self.__resolving and not is_symbol:
            handle = setting_fn(self.owner)
            if not handle.has_been_called:
                oname = self.owner.name
                LOGGER.warning(
                    "Direct setting of %s.%s is not recommended. You should "
                    "use %s.%s to set this parameter.",
                    oname,
                    self.name,
                    oname,
                    handle.__name__,
                )

        if self.locked:
            raise ParameterLocked()

        if is_symbol:
            for p in value.parameters():
                if p == self.ref:
                    raise ValueError(f"Cannot set value of {self.component.name}.{self.name} to refer to itself")

        if self.__is_tunable and self.state == ParameterState.Symbolic:
            LOGGER.warn(
                f"{repr(self)}: Setting `is_tunable` to False as new "
                "value is symbolic, is_tunable was previously True."
            )
            self.__is_tunable = False

        if self.__validator is None or not isinstance(value, numbers.Number):
            self.__value = value
        else:
            self.__value = self.__validator(self.owner, value)

        self.__update_state()

        if self.__post_setter is not None:
            self.__post_setter(self.owner)()

    @value.setter
    def value(self, value):
        self._set_value(value)

    cdef void set_double_value(self, double value):
        """
        UNSAFE!
        Only use when you know the parameter should be changing.
        """
        if self.__validator is None:
            self.__value = value
        else:
            self.__value = self.__validator(self.owner, value)

        if self.__post_setter is not None:
            self.__post_setter(self.owner)()

    @property
    def units(self):
        if self.__units is None:
            return ""
        return self.__units

    @property
    def name(self):
        return self.__name

    @property
    def full_name(self):
        """
        :getter: The full name of the parameter: {component name}.{parameter name}.
        """
        return f"{self.component.name}.{self.name}"

    @property
    def component(self):
        return self.__component()

    @property
    def owner(self):
        return self.__component()

    @property
    def locked(self):
        return self._locked

    @property
    def _model(self):
        """
        Returns the model that this component is connected to. Raises an exception if
        it is not connected to anything to stop code accidently using unconnected
        components by accident.

        Returns
        -------
        :class:`.model.Model`

        Raises
        ------
        :class:`.exceptions.ComponentNotConnected`
        """
        if self.__component() is None:
            raise ComponentNotConnected("Lost weak reference")
        else:
            return self.__component()._model

    def _set(self, value):
        self.value = value

    def __str__(self):
        units = self.units
        if units:
            units = " " + units
        return f"{self.value}{units}"

    def __repr__(self):
        if self.__component() is None:
            return f"<LOST WEAKREF.{self.name}={self.value}>"
        else:
            return f"<{self.__component().name}.{self.name}={self.value} @ {hex(id(self))}>"

    def __pow__(self, power, order):
        return self.value ** power

    def __mul__(A, B):
        if isinstance(A, Parameter):
            return A.value * B
        else:
            return A * B.value

    def __add__(A, B):
        if isinstance(A, Parameter):
            return A.value + B
        else:
            return A + B.value

    def __sub__(A, B):
        if isinstance(A, Parameter):
            return A.value - B
        else:
            return A - B.value

    def __pos__(self):
        return self

    def __neg__(self):
        return -1 * self

    def __floordiv__(A, B):
        if isinstance(A, Parameter):
            return A.value // B
        else:
            return A // B.value

    def __truediv__(A, B):
        if isinstance(A, Parameter):
            return A.value / B
        else:
            return A / B.value

    def __complex__(self):
        return complex(self.value)

    def __float__(self):
        return float(self.value)

    def __int__(self):
        return int(self.value)


cdef class GeometricParameter(Parameter):
    """Specialised parameter class for variables which are dependencies
    of ABCD matrices. These include surface radii of curvature, lens focal
    lengths, beamsplitter angles of incidence, space lengths and space
    refractive indices.

    When setting the value of a GeometricParameter, the dependent ABCD
    matrices get updated efficiently via the `update_abcd_matrices` C method.
    """
    def __init__(self, name, description, value, units, flag, component):
        super().__init__(name, description, value, units, flag, component)

        self.is_nr = name == "nr"

    def __deepcopy__(self, memo):
        new = GeometricParameter.__new__(GeometricParameter)
        memo[id(self)] = new
        self.__cdeepcopy__(new, memo)

        # Manually update the weakrefs to be correct
        id_component = id(self.component)

        if id_component not in memo:
            # We need to update this reference later on
            # This will be called when the port property
            # is accessed. When this happens we'll peak back
            # at the memo once it has been filled and get
            # the new port reference. After this the refcount
            # for this function should goto zero and be garbage
            # collected
            def update_later():
                new.__component = weakref.ref(memo[id(self.component)])

            new.__component = update_later  # just in case something calls
            # this weakref in the meantime
            memo[id(self.__component()._model)].after_deepcopy.append(update_later)
        else:
            new.__component = weakref.ref(memo[id(self.component)])

        return new

    @cython.boundscheck(False)
    @cython.wraparound(False)
    @cython.initializedcheck(False)
    cdef void update_abcd_matrices(self):
        cdef:
            # TODO (sjr) Should probably re-organise the way these are stored
            #            to avoid needing to make this list each time, but not
            #            a real issue if no bottleneck is found here
            dict abcd_matrices = self.component._abcd_matrices
            list matrix_handles = list(abcd_matrices.values())

            object full_symbolic # Full symbolic ABCD matrix
            double[:, ::1] M_num # Numeric ABCD matrix
            # The optimised (only changing symbols) symbolic ABCD
            # and corresponding matrix of is_changing flags
            object[:, ::1] cM_sym
            # Note that this is a matrix of ones when not in a simulation
            int[:, ::1] is_changing

            object[:, ::1] M # Actual symbolic matrix to use

        if self.is_nr: # Parameter is a refractive index
            # NOTE (sjr) The Python interaction here looks scary at first
            #            but none of this block actually gets run during
            #            a simulation so have no fear
            from finesse.components import Surface
            if self.component.portA is not None:
                p1_comp = self.component.portA.component
            else:
                p1_comp = None
            if self.component.portB is not None:
                p2_comp = self.component.portB.component
            else:
                p2_comp = None
            # and if either / both ports are associated with Surfaces
            # then append their ABCD matrices so that they get updated
            # too (as some of them depend on nr of attached space)
            if isinstance(p1_comp, Surface):
                matrix_handles.extend(list(p1_comp._abcd_matrices.values()))
            if isinstance(p2_comp, Surface):
                matrix_handles.extend(list(p2_comp._abcd_matrices.values()))

        cdef Py_ssize_t i, j, k
        cdef Py_ssize_t N = len(matrix_handles)
        for i in range(N):
            full_symbolic = matrix_handles[i][0]
            # Total reflection means no symbolic matrix is formed
            # so ignore it and move on
            if full_symbolic is None:
                continue

            M_num = matrix_handles[i][1]
            cM_sym = matrix_handles[i][2]
            is_changing = matrix_handles[i][3]

            if cM_sym is None: # not in a simulation context, use full symbolic matrix
                M = full_symbolic
            else: # use the reduced symbolic matrix during a simulation
                M = cM_sym

            for j in range(2):
                for k in range(2):
                    if is_changing[j][k]:
                        M_num[j][k] = float(M[j][k])

    cdef void set_double_value(self, double value):
        Parameter.set_double_value(self, value)
        self.update_abcd_matrices()

    # NOTE (sjr) Seems that Cython doesn't currently support overriding
    #            of properties for cdef classes, so need to do the below
    #            to get around this
    @property
    def value(self):
        return Parameter._get_value(self)

    @value.setter
    def value(self, value):
        Parameter._set_value(self, value)
        self.update_abcd_matrices()


class _parameter:
    """
    Descriptor class for declaring a simulation parameter. A simulation parameter
    is one that can be changed during a simulation and affect the resulting outputs.
    The idea is that output dependant variables should be marked as having been changed
    or will be changed during a simulation run. This allows us to then optimise parts of
    the model, as we can determine what will or will not be changing. This descriptor is
    paired with the :class:Parameter.

    Parameters can then be superficially locked once a model has been built so accidentally
    changing some parameter that isn't expected to change can flag a warning.
    """

    def __init__(self, fget, fset, flocked, doc=None):
        self.fget = fget
        self.fset = fset
        self.flocked = flocked

        if doc is None and fget is not None:
            doc = fget.__doc__
        self.__doc__ = doc

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        else:
            return self.fget(obj)

    def __set__(self, obj, value):
        if self.flocked(obj):
            raise ParameterLocked()
        else:
            self.fset(obj, value)

    def __delete__(self, obj):
        raise AttributeError("can't delete parameter")

    def getter(self, fget):
        return type(self)(fget, self.fset, self.fdel, self.__doc__)

    def setter(self, fset):
        return type(self)(self.fget, fset, self.fdel, self.__doc__)


def model_parameter(
    name, description, default_value, rebuild_flag, units=None, validate=None, setter=None,
    post_set=None, is_default=False, is_geometric=False,
):
    """Decorator to register a model parameter field in the class.

    Model parameters are optimised to be varied during an axis scan.
    """
    if validate is None:
        vld = None
    else:
        vld = lambda x, v: getattr(x, validate)(v)

    # setter is the name of a method which will be the only method that can
    # be used to set the parameter (direct setting will be forbidden)
    if setter is None:
        st = None
    else:
        st = lambda x: getattr(x, setter)

    # NOTE (sjr) This doesn't actually get used anymore now that ABCDs are
    #            updated via GeometricParameter, but leaving here anyway
    #            in case some other post-setter is ever needed
    # method which will get called after setting the value
    if post_set is None:
        ps = None
    else:
        ps = lambda x: getattr(x, post_set)

    def func(cls):
        p = _parameter(
            lambda x: getattr(x, f"__param_{name}"),
            lambda x, v: getattr(x, f"__param_{name}")._set(v),
            lambda x: getattr(x, f"__param_{name}").locked,
        )

        cls._param_dict[cls].append((name, description, default_value, units, rebuild_flag, is_geometric))
        cls._validators[cls][name] = vld
        cls._setters[cls][name] = st
        cls._post_setters[cls][name] = ps

        if is_default:
            if cls in cls._default_model_parameter:
                raise ValueError(
                    f"is_default cannot be set for more than one model parameter on {cls!r}"
                )

            cls._default_model_parameter[cls] = name

        setattr(cls, name, p)
        return cls

    return func


def info_parameter(name, description, units=None):
    """Decorator to register an info parameter field in the class.

    Info parameters are purely informative properties, and cannot be directly scanned using an axis.
    """
    def func(cls):
        cls._info_param_dict[cls][name] = (description, units)
        return cls

    return func


class ModelElement:
    """Base for any object which can be an element of a :class:`.Model`.

    When added to a model it will attempt to call the method `_on_add` so that the element can do
    some initialisation if required.

    Parameters
    ----------
    name : str
        Name of newly created model element.
    """

    # A global dictionary to keep a record of all the declared
    # model parameters, this does not store actual references to
    #
    _param_dict = defaultdict(list)
    _validators = defaultdict(dict)
    _setters = defaultdict(dict)
    _post_setters = defaultdict(dict)
    _default_model_parameter = dict()

    # Info parameters.
    _info_param_dict = defaultdict(dict)

    def __new__(cls, name, *args, **kwargs):
        instance = super(ModelElement, cls).__new__(cls)
        instance._params = []
        instance._info_params = instance._info_param_dict[cls]
        instance._ModelElement__name = name

        # Loop through each of the parameters that have been defined
        # in the class and instantiate an object to represent them
        # for this instance of the object
        for name, description, val, unit, flag, is_geometric in instance._param_dict[cls]:
            if is_geometric:
                p = GeometricParameter(name, description, val, unit, flag, instance)
            else:
                p = Parameter(name, description, val, unit, flag, instance)
            setattr(instance, f"__param_{name}", p)
            instance._params.append(p)

        return instance

    def __init__(self, name):
        self.__model = None
        self.__name = check_name(name)
        self._add_to_model_namespace = True
        self._namespace = "."

    def __deepcopy__(self, memo):
        new = object.__new__(type(self))
        memo[id(self)] = new

        # For debugging what causes deepcopy errors
        # try:
        #     for key in self.__dict__:
        #         new.__dict__[key] = deepcopy(self.__dict__[key], memo)
        # except Exception:
        #     print("ERROR on deepcopy", key)
        #     raise

        new.__dict__.update(deepcopy(self.__dict__, memo))

        # Manually update the weakrefs to be correct
        new.__model = weakref.ref(memo[id(self.__model())])
        return new

    def info(self, tablefmt="fancy_grid"):
        """Element information.

        Parameters
        ----------
        tablefmt : str, optional; default: "fancy_grid"
            The plain-text table format to pass to tabulate.

        Returns
        -------
        str
            The formatted info.
        """
        params = self.parameter_table(tablefmt=tablefmt)
        info_params = self.info_parameter_table(tablefmt=tablefmt)

        msg = f"{self.__class__.__name__} {self.name}\n"
        msg += "\nParameters:\n"
        if params is not None:
            msg += params
        else:
            msg += "n/a\n"

        if info_params is not None:
            msg += "\nInformation:\n"
            msg += self.info_parameter_table(tablefmt=tablefmt)

        return msg

    def parameter_table(self, tablefmt="fancy_grid"):
        """Model parameter table.

        Parameters
        ----------
        tablefmt : str, optional; default: "fancy_grid"
            The plain-text table format to pass to tabulate.

        Returns
        -------
        str
            The formatted parameter info table.
        None
            If there are no parameters.
        """
        from tabulate import tabulate

        if not self.parameters:
            return

        table = []
        headers = ["Description", "Value"]

        # Loop in reverse so we can keep the natural order of each element's parameters in its
        # corresponding model parameter class decorators.
        for field in reversed(self.parameters):
            table.append([field.description, field])

        return tabulate(table, headers, tablefmt=tablefmt)

    def info_parameter_table(self, tablefmt="fancy_grid"):
        """Info parameter table.

        This provides a table with useful fields in addition to those contained in
        :meth:`.parameter_table`.

        Parameters
        ----------
        tablefmt : str, optional; default: "fancy_grid"
            The plain-text table format to pass to tabulate.

        Returns
        -------
        str
            The formatted extra info table.
        None
            If there are no info parameters.
        """
        from tabulate import tabulate

        if not self._info_params:
            return

        # Loop in reverse so we can keep the natural order of each element's parameters in its
        # corresponding info parameter class decorators.
        table = [
            [description, getattr(self, name)]
            for name, (description, _) in reversed(self._info_params.items())
        ]
        headers = ["Description", "Value"]

        return tabulate(table, headers, tablefmt=tablefmt)

    @property
    def parameters(self):
        return self._params.copy()

    @property
    def default_model_parameter(self):
        """The default parameter to assume when the component is directly referenced.

        This is used for example in kat script when the component is directly referenced in an
        expression, instead of the model parameter, e.g. &l1 instead of &l1.P.

        Returns
        -------
        str
            The name of the default model parameter.

        None
            If there is no default.
        """
        return self._default_model_parameter.get(self.__class__)

    @property
    def name(self):
        """Name of the element.

        Returns
        -------
        str
            The name of the element.
        """
        return self.__name

    @property
    def ref(self):
        """Reference to the default model parameter, if set.

        Returns
        -------
        :class:`.ParameterRef`
            Reference to the default model parameter, if set.

        Raises
        ------
        ValueError
            If there is no default model parameter set for this element.
        """
        if self.default_model_parameter is None:
            # Note: can't be AttributeError because ModelParameterReferenceClosure ignores them.
            raise ValueError(
                f"{self.name} cannot be referenced because {self.__class__.__name__} has no "
                f"default model parameter"
            )

        return getattr(self, self.default_model_parameter).ref

    @property
    def _model(self):
        """
        Internal reference to the model this element has been added to.

        Raises
        ------
        ComponentNotConnected when not connected
        """
        if self.__model is None:
            raise ComponentNotConnected(f"{self.name} is not connected to a model")
        else:
            return self.__model()

    @property
    def has_model(self):
        return self.__model is not None

    def _set_model(self, model):
        """
        A :class:`.Model` instance calls this to associate itself
        with the element.

        .. note::
            This method should never be called by the user, it should
            only be called internally by the :class:`.Model` class.

        Parameters
        ----------
        model : :class:`.Model`
            The model to associate with this element.

        Raises
        ------
        Exception
            If the model is already set for this element.
        """
        if self.__model is not None:
            raise Exception("Model is already set for this element")

        self.__model = weakref.ref(model)

    def _reset_model(self, new_model):
        self.__model = weakref.ref(new_model)

    def _setup_changing_params(self):
        # N.B. Decorators are evaluated from inside - out, so to make the order returned here match
        # the order defined, we must reverse self.parameters
        self._params_changing = set(
            p for p in reversed(self.parameters) if p.is_changing
        )
        self._params_evald = {
            p.name: (p.value.eval() if hasattr(p.value, "eval") else p.value)
            for p in reversed(self.parameters)
        }

    def _clear_changing_params(self):
        self._params_changing = None
        self._params_evald = None

    def _eval_parameters(self):
        """
        Only call this methods when the model is built. It is optimised
        for returned changed parameter values in this state.

        To get a dictionary of parameter values in other cases use:

        >>>> values = {p.name:p.eval() for p in element.parameters}

        Returns
        -------
        params : dict(str:float)
            Dictionary of parameter values
        params_changing : set(str)
            A set of parameter names which are changing.
        """
        # Now we know which are evaluable so no need for repeated checks
        # Also reduce memory bashing creating a ton of dictionaries and
        # reuse just one.
        for p in self._params_changing:
            self._params_evald[p.name] = p.eval()

        return self._params_evald, self._params_changing


class ElementValues:
    """Standard Python object which is used to store an Elements Parameter values.
    This is used in the default case where no optimised C class is provided."""
    pass


cdef class BaseCValues:
    """Base class that elements should use for storing their parameter
    values. This contains a generic method for storing a pointers to the
    double parameter values, which is intialised using `setup()`.

    Each Parameter of an element should result in a double. This won't handle
    any other types of data.
    """
    def __cinit__(self):
        self.ptr = NULL
        self.N = 0

    cdef setup(self, tuple params, Py_ssize_t data_size, double** data_start):
        if self.ptr != NULL:
            raise ValueError("Memory already allocated")
        if data_start == NULL:
            raise ValueError("data_start == NULL")

        self.params = params
        self.N = data_size//sizeof(double)

        if len(self.params) != self.N:
            raise ValueError("Tuple of parameters and length of double pointers does not mactch")

        self.ptr = <double**> calloc(self.N, sizeof(double*))

        if not self.ptr:
            raise MemoryError()

        memcpy(self.ptr, data_start, data_size)

    def __dealloc__(self):
        if self.ptr != NULL:
            free(self.ptr)
            self.ptr = NULL

    cdef get_param_ptr(self, unicode name, double**ptr):
        """Get a C pointer to where an elements parameter values should be stored.

        Parameters
        ----------
        name : unicode
            Name of the parameter
        ptr : double*
            Pointer to where the parameter pointer should be stored
        """
        if self.ptr == NULL:
            raise ValueError("Value storage pointers not set")
        if ptr == NULL:
            raise ValueError("ptr is NULL")

        idx = self.params.index(name)
        if self.ptr[idx] == NULL:
            raise ValueError(f"Pointer to {name} double is NULL")

        ptr[0] = self.ptr[idx]


cdef class ElementWorkspace:
    """
    This is the most basic workspace for a model element. It keeps track of the owner element and
    its parameter values in the `self.values` object.
    """
    def __cinit__(self, *args, **kwargs):
        self.num_changing_parameters = 0
        self.chprm = NULL
        self.chprm_target = NULL
        self.chprm_lambda = NULL
        self.owner_id = -1
        self.first = True

    def __init__(self, object owner, object values=None):
        cdef:
            Parameter p
            int i
            object lmd
        self.owner = owner

        if values is None:
            self.values = ElementValues()
            self.type_c_values = None
            self.is_c_values = False
        else:
            if not isinstance(values, BaseCValues):
                raise Exception("Values object should be a derivative of BaseCValues")

            self.values = values
            self.type_c_values = type(values)
            self.is_c_values = True

            # Here we setup for fast parameter setting by storing
            # the pyobject pointers to Parameters and also a double
            # pointer to the value
            for p in owner.parameters:
                if p.is_changing:
                    self.num_changing_parameters += 1

            if self.num_changing_parameters > 0:
                self.chprm = <PyObject**> calloc(self.num_changing_parameters, sizeof(PyObject*))
                self.chprm_target = <double**> calloc(self.num_changing_parameters, sizeof(double*))
                self.chprm_lambda = <PyObject**> calloc(self.num_changing_parameters, sizeof(PyObject*))
                i = 0
                for p in owner.parameters:
                    if p.is_changing:
                        if p.state == ParameterState.Symbolic:
                            lbd = p.lambdify()
                            self.chprm_lambda[i] = <PyObject*>lbd
                            Py_XINCREF(self.chprm_lambda[i])

                        self.chprm[i] = <PyObject*>p
                        Py_XINCREF(self.chprm[i])
                        (<BaseCValues>self.values).get_param_ptr(p.name, &self.chprm_target[i])
                        i += 1

    cpdef update_parameter_values(self):
        """Updates the `self.values` container which holds the latest values
        of this elements parameters.
        """
        cdef unicode p

        if self.first or not self.is_c_values:
            # First go just fill everything.
            # This is fairly slow but robust for any python object...
            vals, _ = self.owner._eval_parameters()
            for p in vals:
                if vals[p] is not None:
                    setattr(self.values, p, vals[p])
                else:
                    setattr(self.values, p, 0)

            self.first = False

        elif self.num_changing_parameters > 0:
            # Here we do some lower level setting of parameters using pointers
            # to the workspace.value.parameter double variable to speed things up
            for i in range(self.num_changing_parameters):
                if self.chprm_target[i] == NULL or self.chprm[i] == NULL:
                    raise MemoryError()

                if (<Parameter>self.chprm[i]).state == ParameterState.Numeric:
                    self.chprm_target[i][0] = (<Parameter>self.chprm[i]).__value
                elif (<Parameter>self.chprm[i]).state == ParameterState.NONE:
                    self.chprm_target[i][0] = 0 # maybe should be NaN?
                elif (<Parameter>self.chprm[i]).state == ParameterState.Symbolic:
                    self.chprm_target[i][0] = (<object>self.chprm_lambda[i])()
                else:
                    raise ValueError("Parameter state was unexpected")


    def __dealloc__(self):
        if self.num_changing_parameters > 0:
            for i in range(self.num_changing_parameters):
                if (<Parameter>self.chprm[i]).state == ParameterState.Symbolic:
                    Py_XDECREF(self.chprm_lambda[i])

                if self.chprm[i] == NULL:
                    raise MemoryError()
                Py_XDECREF(self.chprm[i])

            if self.chprm != NULL:
                free(self.chprm)
                self.chprm = NULL
            if self.chprm_lambda != NULL:
                free(self.chprm_lambda)
                self.chprm_lambda = NULL
            if self.chprm_target != NULL:
                free(self.chprm_target)
                self.chprm_target = NULL
