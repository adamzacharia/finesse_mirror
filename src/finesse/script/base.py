"""Base parser interface."""

import abc
import logging

from .. import Model

LOGGER = logging.getLogger(__name__)


class BaseKatParser(metaclass=abc.ABCMeta):
    """Base kat parser defining the interface that concrete parsers should implement."""

    def parse(self, text, model=None, **kwargs):
        """Parse kat code into a model.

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

    def parse_file(self, fobj, model=None, **kwargs):
        """Parse kat code from a file into a model.

        Parameters
        ----------
        fobj : str or IO object
            The path or file object to read kat script from. If an open file object is passed, it
            will be read from and left open. If a path is passed, it will be opened, read from, then
            closed.

        model : :class:`.Model`, optional
            Model object to add components to. If not specified, a new model will be created.

        Other Parameters
        ----------------
        kwargs
            Anything else supported by the parser.
        """
        close = False

        if isinstance(fobj, str):
            fobj = open(fobj, "r")
            close = True  # Close the file we just opened once we're done.

        LOGGER.info(f"Parsing kat script from {fobj.name}")

        try:
            return self.parse(fobj.read(), model=model, **kwargs)
        finally:
            if close:
                fobj.close()

    @abc.abstractmethod
    def _do_parse(self, text, model):
        raise NotImplementedError


class BaseKatGenerator(metaclass=abc.ABCMeta):
    """Base kat generator defining the interface that concrete generators should implement."""

    def dump(self, model, **kwargs):
        """Serialize model to kat script and return as a string.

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

    def dump_file(self, fobj, model, **kwargs):
        """Serialize model to kat script and write to a file.

        Parameters
        ----------
        fobj : str or IO object
            The path or file object to write kat script to. If an open file object is passed, it
            will be written to and left open. If a path is passed, it will be opened, written to,
            then closed.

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
        close = False

        if isinstance(fobj, str):
            fobj = open(fobj, "w")
            close = True  # Close the file we just opened once we're done.

        LOGGER.info(f"Dumping kat script to {fobj.name}")

        try:
            fobj.writelines(self.dump(model, **kwargs))
        finally:
            if close:
                fobj.close()

    @abc.abstractmethod
    def _do_generate(self, model, **kwargs):
        raise NotImplementedError
