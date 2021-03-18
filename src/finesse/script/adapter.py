"""Kat script to Finesse object adapters."""

import abc
import inspect
import logging

LOGGER = logging.getLogger(__name__)


def remove_signature_parameters(signature, remove_first=True, remove_extra=None):
    """Remove any parameter whose name appears in `remove` from `signature`.

    There is also the option to remove the first parameter, which is usually "self" (in
    the case of methods) or some parameter that receives the container (e.g. a
    :class:`.Model` in the case of commands).
    """
    if not remove_extra:
        remove_extra = []
    parameters = []
    for i, (name, parameter) in enumerate(signature.parameters.items()):
        if i == 0 and remove_first:
            continue
        if name in remove_extra:
            continue
        parameters.append(parameter)
    return signature.replace(parameters=parameters)


class BaseAdapter(metaclass=abc.ABCMeta):
    """Adapter defining a kat script instruction and how it maps to/from a type.

    This encapsulates the required information to take a kat script instruction and generate a
    corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...` instruction) and to
    dump that Python object back to kat script.

    This is an abstract class that should be subclassed.

    Parameters
    ----------
    aliases : str or sequence
        The instruction alias(es). The first is considered the full name and is dumped in full
        archival mode. The last is considered the short form name and used in default dump mode. Any
        other specified aliases are only supported for parsing.

    setter : type
        The Python setter type for this instruction. This is used to build Python objects for
        elements, analyses, etc., and to set values in the model for commands.

    getter : type, optional
        The Python getter type for this instruction. This is used to retrieve the object's current
        parameter values to generate its kat script representation.

    singular : bool
        Whether the instruction can only be specified once per script.

    build_last : bool, optional
        Whether to build the Python object last, regardless of dependencies. This is useful for
        elements with implicit dependencies (see e.g. the cavity adapter). Be careful using this
        flag because statements for other adapters that depend on statements for adapters with this
        flag will be built first. Defaults to False.

    can_dump : bool, optional
        Whether the underlying object/field can be dumped when generating kat script. Defaults to
        True.

    Raises
    ------
    ValueError
        If `aliases` sequence has less than 1 entry.
    """

    def __init__(
        self,
        aliases,
        setter,
        getter=None,
        singular=False,
        build_last=False,
        can_dump=True,
    ):
        if isinstance(aliases, str):
            aliases = [aliases]

        if len(aliases) < 1:
            raise ValueError("At least one alias must be specified in 'aliases'")

        if can_dump:
            if getter is None:
                raise ValueError(
                    f"{self!r} requires getter to be set if can_dump is True"
                )

        self.aliases = aliases
        self.setter = setter
        self.getter = getter
        self.singular = singular
        self.build_last = build_last
        self.can_dump = can_dump

    @property
    def full_name(self):
        return self.aliases[0]

    @property
    def short_name(self):
        return self.aliases[-1]

    @abc.abstractmethod
    def apply(self, model, *args, **kwargs):
        raise NotImplementedError

    @abc.abstractmethod
    def get(self, item):
        raise NotImplementedError

    @property
    def docobj_type(self):
        """Type to use to get the Python object's docstring.

        Notes
        -----
        This assumes that classes contain the documentation for the `__init__` method, in line with
        the Numpydoc convention.
        """
        signature_type = self.setter

        if isinstance(signature_type, property):
            # Use the setter's signature.
            signature_type = signature_type.fset

        return signature_type

    def doc_signature(self, exclude_name=False):
        """The signature of the documentation object.

        This is an ordered mapping of the Python object's supported parameters to
        :py:class:`inspect.Parameter` objects.

        Parameters
        ----------
        exclude_name : bool, optional
            Exclude the `name` parameter. This is useful for code that already handles the name
            separately. Defaults to `False`.

        Returns
        -------
        :py:class:`inspect.Signature`
            The documentation object's pseudo-signature.
        """
        return remove_signature_parameters(
            inspect.signature(self.docobj_type),
            remove_first=True,
            remove_extra=["name"] if exclude_name else [],
        )

    @property
    def call_signature_type(self):
        """Type to use to get the Python object's call signature."""
        signature_type = self.setter

        if inspect.isclass(signature_type):
            # Use the init method.
            signature_type = signature_type.__init__
        elif isinstance(signature_type, property):
            # Use the setter's signature.
            signature_type = signature_type.fset

        return signature_type

    def call_signature(self, exclude_name=False):
        """The call signature of the corresponding Python object constructor.

        This is an ordered mapping of the Python object's supported parameters to
        :py:class:`inspect.Parameter` objects.

        Parameters
        ----------
        exclude_name : bool, optional
            Exclude the `name` parameter. This is useful for code that already handles the name
            separately. Defaults to `False`.

        Returns
        -------
        :py:class:`inspect.Signature`
            The call object's pseudo-signature.
        """
        return remove_signature_parameters(
            inspect.signature(self.call_signature_type),
            remove_first=True,
            remove_extra=["name"] if exclude_name else [],
        )

    @property
    def dump_signature_type(self):
        signature_type = self.getter

        if inspect.isclass(signature_type):
            # Use the init method.
            signature_type = signature_type.__init__
        elif isinstance(signature_type, property):
            # Use the getter's signature.
            signature_type = signature_type.fget

        return signature_type

    def dump_signature(self, exclude_name=False):
        """The Python object constructor call signature as available to the generator.

        This is used when generating kat script for the corresponding Python object and may exclude
        or include parameters found or not found in the real Python object constructor, e.g. to
        allow a kat script command to use different arguments to that of the Python API.

        Parameters
        ----------
        exclude_name : bool, optional
            Exclude the `name` parameter. This is useful for code that already handles the name
            separately. Defaults to `False`.

        Returns
        -------
        :py:class:`inspect.Signature`
            The dump object's pseudo-signature.
        """
        return remove_signature_parameters(
            inspect.signature(self.dump_signature_type),
            remove_first=True,
            remove_extra=["name"] if exclude_name else [],
        )

    def __repr__(self):
        return f"<{self.__class__.__name__}.{self.full_name} @ {hex(id(self))}>"


class ModelObject(BaseAdapter, metaclass=abc.ABCMeta):
    """Mixin for adapters that control Python objects directly (e.g. elements)."""

    def compile(self, args, kwargs):
        return self.setter(*args, **kwargs)


class ElementAdapter(ModelObject, BaseAdapter):
    """Adapter for elements.

    Implements a `compile` method create an element.
    """

    def apply(self, model, item):
        model.add(item)

    def get(self, item):
        if not self.can_dump:
            LOGGER.debug(f"{self!r} has no kat script representation")
            return

        element_name = None
        kwargs = {}
        for arg, param in self.dump_signature().parameters.items():
            name = param.name
            try:
                # Try to get the attribute value.
                value = getattr(item, name)
            except AttributeError as e:
                if param.kind not in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.VAR_KEYWORD,
                ):
                    raise

                raise RuntimeError(
                    f"Adapter '{self}' defines variadic argument '{name}' but the corresponding "
                    f"item '{item!r}' has no attribute {name}. This attribute is required in "
                    f"order to allow generation of kat script. Alternatively, an `arg_proxy_map` "
                    f"can be specified in the adapter constructor to define a proxy attribute to "
                    f"use instead of '{name}'."
                ) from e

            if name == "name":
                element_name = value
            else:
                kwargs[name] = value

        return element_name, [], kwargs


class CommandAdapter(BaseAdapter):
    """Adapter for commands.

    Commands set properties of a :class:`.Model`.
    """

    def apply(self, model, allargs):
        # Compiler passes this method (args, kwargs) when building commands.
        args, kwargs = allargs
        return self.setter(model, *args, **kwargs)

    def get(self, model):
        if not self.can_dump:
            LOGGER.debug(f"{self!r} has no kat script representation")
            return []

        proxies = self.getter(model)

        if proxies is None:
            LOGGER.debug(f"skipping serialisation of empty {self!r} value")
            return []

        return [CommandProxy(self, *args, **kwargs) for args, kwargs in proxies]


class AnalysisAdapter(ModelObject, BaseAdapter):
    """Adapter for analyses."""

    def apply(self, model, item):
        model.analysis = item

    def get(self, item):
        if not self.can_dump:
            LOGGER.debug(f"{self!r} has no kat script representation")
            return

        kwargs = {}
        for arg, param in self.dump_signature().parameters.items():
            name = param.name
            try:
                # Try to get the attribute value.
                value = getattr(item, name)
            except AttributeError as e:
                if param.kind not in (
                    inspect.Parameter.VAR_POSITIONAL,
                    inspect.Parameter.VAR_KEYWORD,
                ):
                    raise

                raise RuntimeError(
                    f"Adapter '{self}' defines variadic argument '{name}' but the corresponding "
                    f"item '{item!r}' has no attribute {name}. This attribute is required in "
                    f"order to allow generation of kat script. Alternatively, an `arg_proxy_map` "
                    f"can be specified in the adapter constructor to define a proxy attribute to "
                    f"use instead of '{name}'."
                ) from e

            kwargs[name] = value

        return [], kwargs


class ElementProxy:
    """Container for top level model elements, used by the generator."""

    def __init__(self, element):
        self.element = element


class CommandProxy:
    """Container for top level commands, used by the generator."""

    def __init__(self, adapter, *args, **kwargs):
        self.adapter = adapter
        self.args = args
        self.kwargs = kwargs
