"""Kat script to Finesse object adapters."""

import abc
import inspect
import logging

LOGGER = logging.getLogger(__name__)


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

    ptype : type
        The Python type this instruction interacts with. This is used to build Python objects for
        elements, analyses, etc., and to set values in the model for commands. It is also used as
        the source for the supported parameters and documentation for kat script dumping and syntax
        documentation.

    singular : bool
        Whether the instruction can only be specified once per script.

    callspec : mapping
        Specification to define how parameters are dumped. This should be a mapping containing:

            exclude
                A list of parameter names to exclude from those found in the signature of `ptype`.
                Note that `self` is by default excluded from the list of parameter values.

    arg_proxy_map : ordered mapping, optional
        An ordered mapping of constructor argument names to a tuple containing the positional and
        keyword arguments to create a corresponding :py:class:`inspect.Parameter` object.

        This map is used when dumping an object to kat script as an alternative to the default
        mechanism of inspecting the Python object's signature to determine which of its attributes
        to dump. When specified, only the attributes corresponding to entries in this map are
        dumped. This mapping lets the kat script generator behave as if that argument really were
        part of the constructor's signature.

        For example, it may be useful to dump the attribute `w0` from an object but represent it as
        proxy argument `winit` in the corresponding kat script command. In this case, a fake
        :py:class:`inspect.Parameter` is created using the definition in this map to represent the
        parameter `winit`. The entry in the mapping would then be
        ``"winit": (("w0", inspect.Parameter.POSITIONAL_OR_KEYWORD), {})``.

        It is also possible to proxy variadic arguments to different fields. For example, the
        following entry would remap `kwargs` to the attribute `_specified_params`:
        ``"kwargs": (("_specified_params", inspect.Parameter.VAR_KEYWORD), {})``.

        Note: when a parameter has no explicit default value, the keyword-only argument `default`
        should be left out or set to :py:attr:`inspect.Parameter.empty`.

    build_last : bool, optional
        Whether to build the Python object last, regardless of dependencies. This is useful for
        elements with implicit dependencies (see e.g. the cavity adapter). Be careful using this
        flag because statements for other adapters that depend on statements for adapters with this
        flag will be built first. Defaults to False.

    can_dump : bool, optional
        Whether the underlying ptype can be dumped when generating kat script. Defaults to True.

    Raises
    ------
    ValueError
        If `aliases` sequence has less than 1 entry.
    """

    def __init__(
        self,
        aliases,
        ptype,
        singular,
        callspec,
        arg_proxy_map=None,
        build_last=False,
        can_dump=True,
    ):
        if isinstance(aliases, str):
            aliases = [aliases]

        if len(aliases) < 1:
            raise ValueError("At least one alias must be specified in 'aliases'")

        self.aliases = aliases
        self.ptype = ptype
        self.singular = singular

        # Ensure default keys are present.
        self.callspec = {**{"exclude": []}, **callspec}

        self._arg_proxy_map = arg_proxy_map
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
    def docstring_type(self):
        """Type to use to get the Python object's docstring.

        Notes
        -----
        This assumes that classes contain the documentation for the `__init__` method, in line with
        the Numpydoc convention.
        """
        docstring_type = self.ptype

        if isinstance(docstring_type, property):
            # By convention, properties are documented in the getter.
            docstring_type = docstring_type.fget

        return docstring_type

    @property
    def signature_type(self):
        """Type to use to get the Python object's call signature."""
        signature_type = self.ptype

        if inspect.isclass(signature_type):
            # Use the init method.
            signature_type = signature_type.__init__
        elif isinstance(signature_type, property):
            # Use the setter's signature.
            signature_type = signature_type.fset

        return signature_type

    @property
    def signature_type_excluded_args(self):
        """Arguments to exclude from those found in the Python object's signature.

        Returns
        -------
        sequence
            Sequence of strings representing the names of parameters to exclude.
        """
        return self.callspec["exclude"]

    @property
    def signature(self):
        """The call signature of the corresponding Python object constructor.

        This is an ordered mapping of the Python object's supported parameters to
        :py:class:`inspect.Parameter` objects, with any excluded arguments defined in
        :attr:`.callspec` removed.

        Returns
        -------
        :py:class:`inspect.Signature`
            The Python object constructor's pseudo-signature.
        """
        sig = inspect.signature(self.signature_type)

        parameters = []
        for name, parameter in sig.parameters.items():
            if name in self.signature_type_excluded_args:
                continue
            parameters.append(parameter)

        return sig.replace(parameters=parameters)

    @property
    def signature_positional_args(self):
        """Ordered mapping of the Python object's supported positional parameters."""
        return {
            name: param
            for name, param in self.signature.parameters.items()
            if param.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        }

    @property
    def signature_keyword_args(self):
        """Ordered mapping of the Python object's supported keyword parameters."""
        return {
            name: param
            for name, param in self.signature.parameters.items()
            if param.kind
            in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
        }

    @property
    def signature_variadic_params(self):
        """Ordered mapping of the Python object's supported variadic parameters."""
        return {
            name: param
            for name, param in self.signature.parameters.items()
            if param.kind
            in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
        }

    @property
    def proxy_signature(self):
        """The Python object constructor call signature as available to the generator.

        Usually, this just returns the same value as :meth:`.signature`; however, if an argument
        proxy map has been specified in this adapter, it will instead build and return a signature
        object using only what is defined there.

        This is used when generating kat script for the corresponding Python object and may exclude
        or include parameters found or not found in the real Python object constructor, e.g. to
        allow a kat script command to use different arguments to that of the Python API.

        Returns
        -------
        :py:class:`inspect.Signature`
            The Python object constructor's pseudo-signature.
        """
        if self._arg_proxy_map is None:
            return self.signature

        LOGGER.debug(
            f"{self!r} defines an argument proxy map which overrides the default signature"
        )

        parameters = [
            inspect.Parameter(*args, **kwargs)
            for args, kwargs in self._arg_proxy_map.values()
        ]

        return inspect.Signature(parameters)

    def __repr__(self):
        return f"<{self.__class__.__name__}.{self.full_name} @ {hex(id(self))}>"


class ModelObject(BaseAdapter, metaclass=abc.ABCMeta):
    """Mixin for adapters that control Python objects directly (e.g. elements)."""

    def compile(self, args, kwargs):
        return self.ptype(*args, **kwargs)

    def get(self, item):
        if not self.can_dump:
            LOGGER.debug(f"{self!r} has no kat script representation")
            return

        kwargs = {}
        for arg, param in self.proxy_signature.parameters.items():
            name = param.name
            try:
                # Try to get the attribute value.
                kwargs[name] = getattr(item, name)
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

        return [], kwargs


class ElementAdapter(ModelObject, BaseAdapter):
    """Adapter for elements.

    Implements a `compile` method create an element.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(
            *args, singular=False, callspec={"exclude": ["self", "name"]}, **kwargs,
        )

    def apply(self, model, item):
        model.add(item)


class CommandAdapter(BaseAdapter):
    """Adapter for commands.

    Commands set properties of a :class:`.Model`.
    """

    def __init__(self, *args, setter_proxy, getter_proxy=None, can_dump=True, **kwargs):
        super().__init__(*args, can_dump=can_dump, **kwargs)

        if can_dump:
            if getter_proxy is None:
                raise ValueError(f"{self!r} requires `getter_proxy` if can_dump=True")

        self.getter_proxy = getter_proxy
        self.setter_proxy = setter_proxy

    def apply(self, model, allargs):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.
        """
        return self.setter_proxy(model, *allargs)

    def get(self, model):
        if not self.can_dump:
            LOGGER.debug(f"{self!r} has no kat script representation")
            return []

        proxies = self.getter_proxy(model)

        if proxies is None:
            LOGGER.debug(f"skipping serialisation of empty {self!r} value")
            return []

        return [CommandProxy(self, *args, **kwargs) for args, kwargs in proxies]


class AnalysisAdapter(ModelObject, BaseAdapter):
    """Adapter for analyses."""

    def __init__(self, *args, **kwargs):
        super().__init__(
            *args, singular=False, callspec={"exclude": ["self"]}, **kwargs,
        )

    def apply(self, model, item):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.
        """
        model.analysis = item


class CommandProxy:
    """Handles getting parameters out of the model that represent commands in kat script."""

    def __init__(self, adapter, *args, **kwargs):
        self.adapter = adapter
        self.args = args
        self.kwargs = kwargs
