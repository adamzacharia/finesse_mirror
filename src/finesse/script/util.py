from itertools import groupby
from collections import defaultdict


def index_ranges(intlist):
    """Return a list of range strings from the list of integers.

    [1, 2, 4, 5, 6, 7, 9] -> ["1-2", "4-7", "9"]

    Based on https://stackoverflow.com/a/9471386/2251982.
    """

    def sub(x):
        return x[1] - x[0]

    for k, iterable in groupby(enumerate(sorted(intlist)), sub):
        indices = list(iterable)
        if len(indices) == 1:
            yield str(indices[0][1])
        else:
            yield f"{indices[0][1]}-{indices[-1][1]}"


def scriptsorted(items):
    """Sort :class:`.TokenContainer` items by their script position."""
    return sorted(items, key=lambda item: item.start)


def duplicates(items, key=None):
    """Get duplicate keys and values in the 1D sequence `items`.

    Examples
    --------
    >>> [k for k, g in groupby_noncontiguous("AAAABBCDAAB")]
    ["A", "B", "C", "D"]

    >>> [list(g) for k, g in groupby("AAAABBCDAAB")]
    [["A", "A", "A", "A", "A", "A"], ["B", "B", "B"], ["C"], ["D"]]
    """
    if key is None:
        key = lambda item: item
    groups = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return [(k, v) for k, v in groups.items() if len(v) > 1]
