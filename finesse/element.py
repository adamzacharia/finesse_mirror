"""
A sub-module containing the :class:`.ModelElement` class
used as a base for any object type which is associated
with a :class:`.Model` instance.
"""

import weakref

from .utilities import check_name

class ModelElement(object):
    """
    The base class for any object which can be an element
    of a :class:`.Model`.
    """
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
        """
        if self.__model is None:
            return None
        else:
            return self.__model()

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
