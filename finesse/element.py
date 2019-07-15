"""
A sub-module containing the :class:`.ModelElement` class
used as a base for any object type which is associated
with a :class:`.Model` instance.
"""

from collections import defaultdict
from enum import Flag, auto
import weakref

import numpy as np
import sympy

from finesse.exceptions import ComponentNotConnected, ParameterLocked
from finesse.utilities import check_name

class Rebuild(Flag):
    PlaneWave = auto()
    Frequencies = auto()
    HOM = auto()


class Parameter(object):
    def __init__(self, name, value, flag, component, symbol, symbol_domain):
        self.__name  = name
        self.__value = value
        self.__component = weakref.ref(component)
        if symbol:
            self._symbol = symbol
        else:
            self._symbol = None
        self.__sym_domain = symbol_domain
        self._locked = False
        self.__rebuild_flag = flag
        self.__is_tunable = False

    @property
    def is_tunable(self): return self.__is_tunable
    @is_tunable.setter
    def is_tunable(self, value):
        if self.locked: raise ParameterLocked()
        self.__is_tunable = value

    @property
    def value(self): return self.__value
    @value.setter
    def value(self, value):
        if self.locked: raise ParameterLocked()
        self.__value = value

    @property
    def name(self): return self.__name

    @property
    def component(self): return self.__component()

    @property
    def symbol(self): return self._symbol

    @property
    def symbol_domain(self): return self.__sym_domain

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

    def __repr__(self):
        if self.__component() is None:
            return f"<LOST WEAKREF.{self.name}={self.value}>"
        else:
            return f"<{self.__component().name}.{self.name}={self.value} @ {hex(id(self))}>"

    def __pow__(self, power): return self.value**power
    def __mul__(self, other): return  other * self.value
    def __rmul__(self, other): return other * self.value
    def __add__(self, other): return  other + self.value
    def __radd__(self, other): return other + self.value
    def __sub__(self, other): return  self.value - other
    def __rsub__(self, other): return other - self.value
    def __floordiv__(self, other): return self.value // other
    def __truediv__(self, other): return self.value / other
    def __rtruediv__(self, other): return other / self.value
    def __complex__(self): return complex(self.value)
    def __float__(self): return float(self.value)
    def __int__(self): return int(self.value)
    def __str__(self): return str(self.value)


class parameter(object):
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
    name, default_value, rebuild_flag,
    validate=None, make_symbol=False, symbol_domain=None
):
    if validate is None:
        setter = lambda x,v: getattr(x, f'__param_{name}')._set(v)
    else:
        vld    = lambda x,v: getattr(x, validate)(v)
        setter = lambda x,v: getattr(x, f'__param_{name}')._set(vld(x,v))

    def func(cls):
        p = parameter(lambda x: getattr(x, f'__param_{name}'),
                      lambda x, v: setter(x,v),
                      lambda x: getattr(x, f'__param_{name}').locked
                     )

        cls._param_dict[cls].append((name, default_value, rebuild_flag, make_symbol, symbol_domain))

        setattr(cls, name, p)
        return cls

    return func


class ModelElement(object):
    """
    The base class for any object which can be an element of a :class:`.Model`.

    When added to a model it will attempt to call the method `_on_add` so that
    the element can do some initialisation if required.
    """
    _param_dict = defaultdict(list)

    def __new__(cls, *args, **kwargs):
        instance = super(ModelElement, cls).__new__(cls)
        instance._params = []

        # Loop through each of the parameters that have been defined
        # in the class and instantiate an object to represent them
        # for this instance of the object
        for name, val, flag, make_symbol, symbol_domain in instance._param_dict[cls]:
            p = Parameter(name, val, flag, instance, make_symbol, symbol_domain)
            setattr(instance, f"__param_{name}", p)
            instance._params.append(p)

        return instance

    def __init__(self, name):
        """
        Constructs a new `ModelElement` instance.

        Parameters
        ----------
        name : str
            Name of newly created sub-instance of `ModelElement`.
        """
        self.__model = None
        self.__name  = check_name(name)
        for p in self._params:
            if p.symbol:
                if p.symbol_domain is not None:
                    p._symbol = sympy.Symbol(f"{self.__name}_{p.name}", **p.symbol_domain)
                else:
                    p._symbol = sympy.Symbol(f"{self.__name}_{p.name}")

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
