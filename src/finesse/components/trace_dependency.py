"""Base class for dependencies of beam tracing routines."""

from numbers import Number

from finesse.element import ModelElement


class TraceDependency(ModelElement):
    """Dependency of beam tracing, i.e. :class:`.Cavity` or
    :class:`.Gauss` objects.
    """

    def __init__(self, name, priority=0):
        super().__init__(name)

        self.__priority = priority

    @property
    def priority(self):
        """The priority value of the dependency."""
        return self.__priority

    @priority.setter
    def priority(self, value):
        if not isinstance(value, Number):
            raise TypeError("Expected priority value to be a number.")
        if value < 0:
            raise ValueError("Priority value must not be negative.")

        self.__priority = value
        self._model._resort_trace_dependencies()
