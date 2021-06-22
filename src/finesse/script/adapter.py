"""Interface between KatScript and Finesse.

Adapters provide various useful information to the KatScript compiler about Finesse
objects, and vice versa for the KatScript generator.
"""

import abc
import inspect
import logging

LOGGER = logging.getLogger(__name__)


class ItemAdapter:
    """Adapter defining how a KatScript instruction maps to/from a Python type.

    This encapsulates the required information to take a KatScript instruction and
    generate a corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...`
    instruction), to add it to a :class:`.Model` (or in the case of commands, set some
    model attribute), to dump that Python object back to KatScript, and to generate
    documentation.

    Parameters
    ----------
    aliases : str or sequence
        The instruction alias(es). The first is considered the full name and is dumped
        in full archival mode. The last is considered the short form name and used in
        default dump mode. Any other specified aliases are only supported for parsing.

    getter : :class:`.KatInstructionDumper`, optional
        Object handling the retrieval of parameters from the Python object corresponding
        to this adapter. When called with a container (e.g. a :class:`.Mirror`), it
        should extract parameters and create :class:`.FinesseParameterDump` objects for later
        retrieval.

    factory : :class:`.ItemFactory`, optional

    setter : :class:`.ItemSetter`, optional
        Object handling the setting of parameters in the Python object corresponding to
        this adapter. When called with parameters, it should set values in the
        corresponding Python object.

    documenter : :class:`Documenter`
        Object handling the retrieval of docstrings for the KatScript instruction
        corresponding to this adapter.

    build_last : bool, optional
        Whether to build the Python object last, regardless of dependencies. This is
        useful for elements with implicit dependencies (see e.g. the cavity adapter). Be
        careful using this flag because statements for other adapters that depend on
        statements for adapters with this flag will be built first. Defaults to False.

    Raises
    ------
    ValueError
        If `aliases` sequence has less than 1 entry.
    """

    def __init__(
        self,
        full_name,
        short_name=None,
        other_names=None,
        getter=None,
        factory=None,
        setter=None,
        documenter=None,
        singular=False,
        build_last=False,
    ):
        if other_names is None:
            other_names = []

        self.full_name = full_name
        self.short_name = short_name
        self.other_names = other_names
        self.getter = getter
        self.factory = factory
        self.setter = setter
        self.documenter = documenter
        self.singular = singular
        self.build_last = build_last

    @property
    def aliases(self):
        aliases = [self.full_name]
        if self.short_name:
            aliases.append(self.short_name)
        if self.other_names:
            aliases.extend(self.other_names)
        return aliases

    def __repr__(self):
        return f"<{self.__class__.__name__}.{self.full_name} @ {hex(id(self))}>"


class ItemDumper(metaclass=abc.ABCMeta):
    """Abstract object getter.

    This defines a common interface to retrieve a sequence of
    :class:`.FinesseParameterDump` objects from a Finesse object such as a
    :class:`.Mirror` or :class:`.Model`.
    """

    @abc.abstractmethod
    def __call__(self, adapter, element):
        raise NotImplementedError


class ItemFactory(metaclass=abc.ABCMeta):
    def __call__(self, *args, **kwargs):
        raise NotImplementedError


class ItemSetter(metaclass=abc.ABCMeta):
    """Abstract Finesse object parameter setter.

    This defines a common interface to create and set parameters in a Finesse object.
    """

    @abc.abstractmethod
    def __call__(self, container, item):
        raise NotImplementedError

    @abc.abstractmethod
    def arguments(self):
        raise NotImplementedError

    def positional_args(self, only=False):
        """The non-keyword-only arguments of the call signature.

        Parameters
        ----------
        only : :class:`bool`, optional
            Only include positional-only arguments; defaults to `False`.

        Returns
        -------
        :class:`dict`
            The call object's positional parameters.
        """
        kinds = [inspect.Parameter.POSITIONAL_ONLY]
        if not only:
            kinds.append(inspect.Parameter.POSITIONAL_OR_KEYWORD)
        return self._filter_signature(kinds)

    def keyword_args(self, only=False):
        """The non-positional-only arguments of the call signature.

        Parameters
        ----------
        only : :class:`bool`, optional
            Only include keyword-only arguments; defaults to `False`.

        Returns
        -------
        :class:`dict`
            The call object's keyword parameters.
        """
        kinds = [inspect.Parameter.KEYWORD_ONLY]
        if not only:
            kinds.append(inspect.Parameter.POSITIONAL_OR_KEYWORD)
        return self._filter_signature(kinds)

    def _filter_signature(self, kinds):
        return {
            name: param
            for name, param in self.arguments().items()
            if param.kind in kinds
        }


class ItemDocumenter(metaclass=abc.ABCMeta):
    @abc.abstractmethod
    def docstring(self):
        raise NotImplementedError

    def syntax(self, spec, adapter, short_names=True, optional_as_positional=False):
        from .generator import KatUnbuilder

        unbuilder = KatUnbuilder(spec=spec)

        if short_names and adapter.short_name is not None:
            item_name = adapter.short_name
        else:
            item_name = adapter.full_name

        return self._syntax(
            item_name, unbuilder, optional_as_positional=optional_as_positional
        )

    @abc.abstractmethod
    def _syntax(self, item_name, unbuilder, optional_as_positional):
        raise NotImplementedError
