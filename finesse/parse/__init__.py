"""
Parsing of both Finesse 3 model files and Finesse 2 `.kat` files.

Listed below are all the sub-modules of the ``parse`` module with
a brief description of the contents of each.
"""

import finesse.parse.legacy as legacy
from finesse.parse.parser import KatParser, KatParserError


def get_parser(finesse2=False):
    """Get Finesse parser.

    Parameters
    ----------
    finesse2 : :class:`bool`, optional
        Use the legacy parser.

    Returns
    -------
    :class:`.parser.KatParser` or :class:`.legacy.KatParser`
        The kat parser.
    """
    if finesse2:
        k = legacy.KatParser()
    else:
        k = KatParser()
    return k


__all__ = ("KatParser", "KatParserError", "get_parser")
