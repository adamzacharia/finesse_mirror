import weakref

from .utilities import check_name

class ModelElement(object):
    def __init__(self, name):
        self.__model = None
        self.__name  = check_name(name)
        
    @property
    def name(self): return self.__name
    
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
        Not user-callable

        Model calls this to associate itself with the element
        """
        if self.__model is not None:
            raise Exception("Model is already set for this element")

        self.__model = weakref.ref(model)
              