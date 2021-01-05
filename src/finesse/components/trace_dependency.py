"""Base class for dependencies of beam tracing routines."""

from numbers import Number

from finesse.element import ModelElement


class TraceDependency(ModelElement):
    """Base for classes which are dependency objects of beam tracing.

    Both :class:`.Cavity` and :class:`.Gauss` inherit from this class.

    Parameters
    ----------
    name : str
        Name of newly created trace dependency.

    priority : number, optional; default: 0
        Priority value for beam tracing. Beam tracing dependencies are sorted in descending order
        of priority - i.e. higher priority value dependencies will be traced first. Any dependency
        with a priority value of zero will be traced, after non-zero priority dependencies, in alphabetic
        order of the dependency names.
    """

    def __init__(self, name, priority=0):
        super().__init__(name)

        self.__priority = _check_priority(priority)

    @property
    def priority(self):
        """The priority value of the dependency.

        Larger values indicate higher priority for beam tracing.

        :getter: Returns the priority value.
        :setter: Sets the priority value and resorts the associated
                 :attr:`.Model.trace_order` accordingly.
        """
        return self.__priority

    @priority.setter
    def priority(self, value):
        self.__priority = _check_priority(value)
        self._model._resort_trace_dependencies()


def _check_priority(value):
    if not isinstance(value, Number):
        raise TypeError("Expected priority value to be a number.")
    if value < 0:
        raise ValueError("Priority value must not be negative.")

    return value
