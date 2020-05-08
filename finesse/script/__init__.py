"""Parsing of both Finesse 3 model files and Finesse 2 kat files."""

from .parser import KatParser, KatParserError
from .legacy import KatParser as LegacyKatParser
from .generator import KatGenerator


def parse(text, model=None, **kwargs):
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
    return parser.parse(text, model=model, **kwargs)


def parse_file(path, model=None, **kwargs):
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
    return parser.parse_file(path, model=model, **kwargs)


def parse_legacy(text, model=None, ignored_blocks=None, **kwargs):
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
    parser = LegacyKatParser()
    return parser.parse(text, model=model, ignored_blocks=ignored_blocks, **kwargs)


def parse_legacy_file(path, model=None, ignored_blocks=None, **kwargs):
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
    parser = LegacyKatParser()
    return parser.parse_file(path, model=model, ignored_blocks=ignored_blocks, **kwargs)


def generate(model, **kwargs):
    """Generate kat script from a model.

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
    return generator.generate(model, **kwargs)


def generate_file(path, model, **kwargs):
    """Generate kat script from a model.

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
    return generator.generate_file(path, model, **kwargs)


__all__ = (
    "KatParserError",
    "parse",
    "parse_file",
    "parse_legacy",
    "parse_legacy_file",
    "generate",
    "generate_file",
)
