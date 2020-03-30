"""
Parsing of both Finesse 3 model files and Finesse 2 `.kat` files.

Listed below are all the sub-modules of the ``parse`` module with
a brief description of the contents of each.
"""

import os
from deprecated import deprecated

import finesse.parse.legacy as legacy
from finesse.parse.parser import KatParser, KatParserError

@deprecated(reason="Use the finesse.build(commands) instead")
def parse(commands):
    """
    Parses a mutliline string of Finesse v3 commands and returns
    a constructed `.class`:finesse.model.Model to use.

    Parameters
    ----------
    commands : :class:`str`
        The kat commands to parse. If a file name is used, this file is read and parsed.

    Returns
    -------
    :class:`finesse.model.Model`
        The constructed model.
    """
    return build(commands)

def build(commands):
    """
    Builds a `.class`:finesse.kat.Kat object from a mutliline string of Finesse v3 commands.

    Parameters
    ----------
    commands : :class:`str`
        The kat-script-3 commands to parse. If a file name is used, this file is read and parsed.

    Returns
    -------
    :class:`finesse.kat.Kat`
        The constructed Kat object.
    """
    k = get_parser(False)
    if os.path.isfile(commands):
        k.parse(path=commands)
    else:
        k.parse(text=commands)
    return k.build()

def build_legacy(commands):
    """
    Builds a `.class`:finesse.kat.Kat object from a mutliline string of Finesse v2 commands.

    Parameters
    ----------
    commands : :class:`str`
        The kat-script-2 commands to parse. If a file name is used, this file is read and parsed.

    Returns
    -------
    :class:`finesse.kat.Kat`
        The constructed Kat object.
    """
    k = get_parser(True )
    if os.path.isfile(commands):
        k.parse(path=commands)
    else:
        k.parse(text=commands)
    return k.build()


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
