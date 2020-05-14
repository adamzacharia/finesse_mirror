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

        Other Parameters
        ----------------
        kwargs
            Anything else supported by the parser.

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

        Other Parameters
        ----------------
        kwargs
            Anything else supported by the parser.
        """
        LOGGER.info(f"Parsing kat script from path: {path}")

        with open(path, "r") as fobj:
            return self.parse(fobj.read(), model=model, **kwargs)

    @abc.abstractmethod
    def _do_parse(self, text, model):
        raise NotImplementedError


class BaseKatGenerator(metaclass=abc.ABCMeta):
    """Base kat generator defining the interface that concrete generators should implement."""

    def dump(self, model, **kwargs):
        """Serialise model to kat script and return as a string.

        Parameters
        ----------
        model : :class:`.Model`
            The model to serialise.

        Other Parameters
        ----------------
        full : bool, optional
            Include all supported model and element arguments in the dumped script, including
            defaults. By default this is False so only non-default values are dumped.

        include_meta : bool, optional
            Include metadata in comments in the dumped script; defaults to True.

        Returns
        -------
        str
            The serialised model.
        """
        return "\n".join(self._do_generate(model, **kwargs))

    def dump_file(self, path, model, **kwargs):
        """Serialise model to kat script and store in a file.

        Parameters
        ----------
        path : str
            The path to save the kat script to.

        model : :class:`.Model`
            The model to serialise.

        Other Parameters
        ----------------
        full : bool, optional
            Include all supported model and element arguments in the dumped script, including
            defaults. By default this is False so only non-default values are dumped.

        include_meta : bool, optional
            Include metadata in comments in the dumped script; defaults to True.
        """
        with open(path, "w") as fobj:
            fobj.writelines(self.dump(model, **kwargs))

    @abc.abstractmethod
    def _do_generate(self, model, **kwargs):
        raise NotImplementedError
