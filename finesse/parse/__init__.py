import finesse.parse.legacy as legacy
from finesse.parse.parser import KatParser


def parse(commands, finesse2=False):
    """
    Parses a mutliline string of Finesse commands and returns
    a constructed `.class`:finesse.model.Model to use.

    Returns
    -------
    model : `.class`:finesse.model.Model
        Constructed models
    """
    if finesse2:
        k = legacy.KatParser()
    else:
        k = KatParser()
    k.parse(commands)
    return k.build()
