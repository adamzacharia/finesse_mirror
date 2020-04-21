"""Parsing of both Finesse 3 model files and Finesse 2 kat files."""

from .parser import KatParser, KatParserError
from .legacy import KatParser as LegacyKatParser


def parse(text, model=None, legacy=False, **kwargs):
    """Parse kat script into a model.

    Parameters
    ----------
    text : str
        The kat script to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    legacy : :class:`bool`, optional
        Use the legacy parser.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    if legacy:
        parser = LegacyKatParser()
    else:
        parser = KatParser()
    return parser.parse(text, model=model, **kwargs)


def parse_file(path, model=None, legacy=False, **kwargs):
    """Parse kat script from a file into a model.

    Parameters
    ----------
    path : str
        The kat file path to parse.

    model : :class:`.Model`
        The Finesse model to add the parsed objects to.

    legacy : :class:`bool`, optional
        Use the legacy parser.

    Returns
    -------
    :class:`.Model`
        The parsed model.
    """
    if legacy:
        parser = LegacyKatParser()
    else:
        parser = KatParser()
    return parser.parse_file(path, model=model, **kwargs)


__all__ = ("KatParserError", "parse")
