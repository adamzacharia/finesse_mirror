"""Base parser interface."""

import abc
import logging

from .. import Model

LOGGER = logging.getLogger(__name__)


class BaseKatParser(metaclass=abc.ABCMeta):
    """Base kat parser defining the interface that concrete parsers should implement."""

    def parse(self, text, model=None, **kwargs):
        """Parses kat code into a model.

        Parameters
        ----------
        text : str
            String containing the kat code to be parsed.

        model : :class:`.Model`, optional
            Model object to add components to. If not specified, a new model will be created.

        Returns
        -------
        :class:`.Model`
            The constructed model.

        Raises
        ------
        KatParserError
            If an error occurs during parsing.
        """
        if model is not None:
            LOGGER.info(f"Parsing into existing model {model}.")
        else:
            model = Model()
        return self._do_parse(text, model, **kwargs)

    def parse_file(self, path, model=None, **kwargs):
        """Parses kat code from a file into a model.

        Parameters
        ----------
        path : str
            The path to load kat script from.

        model : :class:`.Model`, optional
            Model object to add components to. If not specified, a new model will be created.
        """
        LOGGER.info(f"Parsing kat script from path: {path}")

        with open(path, "r") as fobj:
            return self.parse(fobj.read(), model=model, **kwargs)

    @abc.abstractmethod
    def _do_parse(self, text, model, **kwargs):
        raise NotImplementedError
