"""Kat script utility functions."""

import abc
import inspect
from itertools import groupby
from collections import defaultdict
from typing import get_type_hints, Any
from dataclasses import dataclass


def index_ranges(intlist):
    """Create a sequence of range strings from a sequence of integers.

    Based on https://stackoverflow.com/a/9471386/2251982.

    Parameters
    ----------
    intlist : sequence
        Integers to convert to range strings.

    Yields
    ------
    str
        The next range string.

    Examples
    --------
    >>> list(index_ranges([1, 2, 4, 5, 6, 7, 9]))
    ["1-2", "4-7", "9"]
    """

    def sub(x):
        return x[1] - x[0]

    for k, iterable in groupby(enumerate(sorted(intlist)), sub):
        indices = list(iterable)
        if len(indices) == 1:
            yield str(indices[0][1])
        else:
            yield f"{indices[0][1]}-{indices[-1][1]}"


def scriptsorted(items, reverse=False):
    """Sort container items by their script position.

    Parameters
    ----------
    items : sequence of :class:`.TokenContainer`
        The container items to sort.

    reverse : bool, optional
        Request the result in descending instead of ascending order.

    Returns
    -------
    list of :class:`.TokenContainer`
        Container items sorted by line number then column.
    """
    return sorted(items, key=lambda item: item.start, reverse=reverse)


def duplicates(items, key=None):
    """Get duplicate keys and values in the 1D sequence `items`.

    Parameters
    ----------
    items : sequence
        The sequence to find duplicates in.

    key : callable, optional
        The key function to use for comparisons. If not specified, defaults to the
        identity function.

    Returns
    -------
    list
        The duplicates in `items`. This is a sequence of tuples containing the result
        of the key function for each entry of `items`, where at least two such keys
        exist, and the original items that matched that `key`.

    Examples
    --------
    >>> [k for k, _ in duplicates("AAAABBCDAAB")]
    ["A", "B", "C", "D"]

    >>> [list(g) for _, g in duplicates("AAAABBCDAAB")]
    [["A", "A", "A", "A", "A", "A"], ["B", "B", "B"], ["C"], ["D"]]
    """
    if key is None:
        key = lambda item: item
    groups = defaultdict(list)
    for item in items:
        groups[key(item)].append(item)
    return [(k, v) for k, v in groups.items() if len(v) > 1]


def merge_attributes(attr1, attr2):
    """Perform a deep attribute dictionary merge.

    This merges list and tuples in `attr1` and `attr2` into one dict. Values that are
    not lists or tuples result in an error. Items in `attr1` appear before those in
    `attr2` where they share the same key.

    Parameters
    ----------
    attr1, attr2 : dict
        The attribute dictionaries to merge.

    Returns
    -------
    dict
        The merged attribute dictionary.

    Raises
    ------
    ValueError
        If a dict value in `attr1` or `attr2` is not a list or tuple.
    """
    out = {}
    secondkeys = set(attr2)

    # Add keys in attr1 and optionally attr2.
    for key, value in attr1.items():
        if isinstance(value, list):
            value = [*value, *attr2.get(key, [])]
        elif isinstance(value, tuple):
            value = (*value, *attr2.get(key, ()))
        elif key in attr2:
            raise ValueError(
                f"don't know how to merge {type(value)} and {type(attr2[key])}"
            )

        out[key] = value
        secondkeys.discard(key)

    # Add keys only in attr2.
    for key in secondkeys:
        out[key] = attr2[key]

    return out


@dataclass
class ParameterDump:
    """A Finesse object parameter name, its current value and annotation.

    This encapsulates a parameter for a KatScript instruction. It can represent Finesse
    object parameters like floats, strings and model parameters.
    """

    name: str
    value: Any
    default: Any = inspect.Parameter.empty
    kind: Any = inspect.Parameter.POSITIONAL_OR_KEYWORD
    annotation: Any = None

    @property
    def is_default(self):
        """Whether the value is the parameter's default."""
        if self.default is inspect.Parameter.empty:
            return False

        try:
            return bool(self.value == self.default)
        except ValueError:
            # Assume we have a sequence.
            return all(self.value == self.default)


class SignatureArgumentMixin(metaclass=abc.ABCMeta):
    def __init__(self, *, sigtype, sig_exclude=None, **kwargs):
        if sig_exclude is None:
            sig_exclude = []

        super().__init__(**kwargs)
        self.sigtype = sigtype
        self._sig_exclude = sig_exclude

    def arguments(self):
        parameters = []
        signature = inspect.signature(self.sigtype)

        for name, parameter in signature.parameters.items():
            if name in self._sig_exclude:
                continue
            parameters.append(parameter)

        return signature.replace(parameters=parameters).parameters


class SignatureAttributeParameterMixin(SignatureArgumentMixin, metaclass=abc.ABCMeta):
    def dump_parameters(self, adapter, obj):
        """Build parameter mapping by retrieving object attributes using the signature.

        Raises
        ------
        NotImplementedError
            If this adapter's :meth:`.signature` contains parameters that are not
            present in `obj`.
        """
        # Get type hints for the dump signature type.
        #
        # NOTE: this information is also included in the :class:`inspect.Parameter`
        # objects returned by :func:`inspect.signature` below, but these are
        # potentially unresolved due to Python 3.9+'s lazily evaluation of
        # annotations (see PEP 563). Instead we use the typing module to grab the
        # resolved type, which is the way recommended by the Python docs.
        hints = get_type_hints(self.sigtype)
        parameters = {}

        for arg, param in self.arguments().items():
            name = param.name

            try:
                # Try to get the attribute value.
                value = getattr(obj, name)
            except AttributeError as e:
                expected_attrib = f"{obj.__class__.__name__}.{name}"
                error_msg = (
                    f"The signature of {repr(self.func)} defines parameter "
                    f"{repr(name)} but there is no corresponding attribute or property "
                    f"present in {repr(obj)}. Ensure that "
                    f"{repr(expected_attrib)} is defined as an attribute or property "
                    f"in {repr(self.func.__class__.__name__)} or set a different type "
                    f"of getter for {repr(adapter)} in the language specification."
                )

                raise NotImplementedError(error_msg) from e

            parameters[name] = ParameterDump(
                name,
                value,
                default=param.default,
                kind=param.kind,
                annotation=hints.get(name),
            )

        return parameters


class DocstringGetterMixin(metaclass=abc.ABCMeta):
    def __init__(self, *, doctype, **kwargs):
        super().__init__(**kwargs)
        self.doctype = doctype

    def docstring(self, short_names=False):
        return self.doctype.__doc__
