"""Parsing and unparsing of Finesse kat files and models."""

from .builder import KatParser
from .legacy import KatParser as LegacyKatParser
from .generator import KatGenerator
from .exceptions import KatParserError, KatReferenceError


def parse(text, model=None):
    """Parse kat script into a model.

    Parameters
    ----------
    text : str
        The kat script to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    parser = KatParser()
    return parser.parse(text, model=model)


def parse_file(path, model=None):
    """Parse kat script from a file into a model.

    Parameters
    ----------
    path : str
        The kat file path to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    parser = KatParser()
    return parser.parse_file(path, model=model)


def parse_legacy(text, model=None, ignored_blocks=None):
    """Parse kat script into a model.

    Parameters
    ----------
    text : str
        The kat script to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    ignored_blocks : list, optional
        A list of names of ``FTBLOCK`` sections in the kat code to leave out of the model;
        defaults to empty list.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    if model:
        # Newly-created models contain an fsig, so we need to account for that
        if len(model.elements) > 1:
            raise ValueError(
                "Legacy parsing of extra commands with an existing model is unsupported. "
                "Please switch to the new syntax, or only call 'parse_legacy' on a complete kat"
                "file."
            )
    parser = LegacyKatParser()
    return parser.parse(text, model=model, ignored_blocks=ignored_blocks)


def parse_legacy_file(path, model=None, ignored_blocks=None):
    """Parse kat script from a file into a model.

    Parameters
    ----------
    path : str
        The kat file path to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    ignored_blocks : list, optional
        A list of names of ``FTBLOCK`` sections in the kat code to leave out of the model;
        defaults to empty list.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    if model:
        # Newly-created models contain an fsig, so we need to account for that
        if len(model.elements) > 1:
            raise ValueError(
                "Legacy parsing of extra commands with an existing model is unsupported. "
                "Please switch to the new syntax, or only call 'parse_legacy' on a complete kat"
                "file."
            )
    parser = LegacyKatParser()
    return parser.parse_file(path, model=model, ignored_blocks=ignored_blocks)


def unparse(model, **kwargs):
    """Serialise a model to kat script.

    Parameters
    ----------
    model : :class:`.Model`
        The Finesse model to generate kat script for.

    Returns
    -------
    str
        The generated kat script.
    """
    generator = KatGenerator()
    return generator.dump(model, **kwargs)


def unparse_file(path, model, **kwargs):
    """Serialise a model to kat script in a file.

    Parameters
    ----------
    path : str
        The kat file path to parse.

    model : :class:`.Model`
        The Finesse model to generate kat script for.

    Returns
    -------
    str
        The generated kat script.
    """
    generator = KatGenerator()
    return generator.dump_file(path, model, **kwargs)


__all__ = (
    "KatParserError",
    "KatReferenceError",
    "parse",
    "parse_file",
    "parse_legacy",
    "parse_legacy_file",
    "unparse",
    "unparse_file",
)
