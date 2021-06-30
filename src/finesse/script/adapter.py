"""Interface between KatScript and Finesse.

Adapters provide various useful information to the KatScript compiler about Finesse
objects, and vice versa for the KatScript generator.
"""

import abc
import inspect
import logging
from typing import get_type_hints, Any, Union, List
from dataclasses import dataclass
from ..parameter import Parameter
from ..element import ModelElement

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
        should extract parameters and create :class:`.FinesseParameterDump` objects for
        later retrieval.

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


class ItemHandler(metaclass=abc.ABCMeta):
    def __init__(self, *, item_type):
        self.item_type = item_type


class ItemDumper(ItemHandler, metaclass=abc.ABCMeta):
    """Abstract object getter.

    This defines a common interface to retrieve a sequence of
    :class:`.FinesseParameterDump` objects from a Finesse object such as a
    :class:`.Mirror` or :class:`.Model`.
    """

    @abc.abstractmethod
    def __call__(self, adapter, container):
        raise NotImplementedError


class ItemFactory(ItemHandler, metaclass=abc.ABCMeta):
    def __call__(self, *args, **kwargs):
        raise NotImplementedError


class ItemSetter(ItemHandler, metaclass=abc.ABCMeta):
    """Abstract Finesse object parameter setter.

    This defines a common interface to create and set parameters in a Finesse object.
    """

    @abc.abstractmethod
    def __call__(self, container, item):
        raise NotImplementedError

    @abc.abstractmethod
    def arguments(self):
        raise NotImplementedError

    def positional_args(self, only=False, keyword_defaults=True):
        """The non-keyword-only arguments of the call signature.

        Parameters
        ----------
        only : :class:`bool`, optional
            Only include positional-only arguments. Defaults to `False`.

        keyword_defaults : :class:`bool`, optional
            Include keyword arguments that have default values. Defaults to `True`.

        Returns
        -------
        :class:`dict`
            The call object's positional parameters.
        """
        kinds = [inspect.Parameter.POSITIONAL_ONLY]
        if not only:
            kinds.append(inspect.Parameter.POSITIONAL_OR_KEYWORD)
        return self._filter_signature(kinds, keyword_defaults=keyword_defaults)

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
        return self._filter_signature(kinds, keyword_defaults=True)

    def _filter_signature(self, kinds, keyword_defaults):
        sig = {}
        for name, param in self.arguments().items():
            if param.kind not in kinds:
                continue

            if not keyword_defaults and param.default is not param.empty:
                continue

            sig[name] = param

        return sig


class ItemDocumenter(ItemHandler, metaclass=abc.ABCMeta):
    @property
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

    def syntax_correction(self, user_directive, spec, optional_as_positional=False):
        """Suggest syntax using the user's directive."""
        from .generator import KatUnbuilder

        unbuilder = KatUnbuilder(spec=spec)

        return self._syntax(
            user_directive, unbuilder, optional_as_positional=optional_as_positional
        )

    @abc.abstractmethod
    def _syntax(self, item_name, unbuilder, optional_as_positional):
        raise NotImplementedError


@dataclass
class ParameterDump:
    """A Finesse object parameter name, its current value and annotation.

    This encapsulates a parameter for a KatScript instruction. It can represent Finesse
    object parameters like floats, strings and model parameters.
    """

    name: str
    value: Any
    default: Any = inspect.Parameter.empty
    other_defaults: list = None
    kind: Any = inspect.Parameter.POSITIONAL_OR_KEYWORD
    annotation: Any = None
    reference: bool = False

    @property
    def is_default(self):
        """Whether the value is the parameter's default."""
        if self.default is inspect.Parameter.empty and self.other_defaults is None:
            return False

        try:
            return any([self.value == default for default in self._defaults])
        except ValueError:
            # Assume we have a sequence.
            return any([all(self.value == default) for default in self._defaults])

    @property
    def _defaults(self):
        yield self.default
        if self.other_defaults:
            yield from self.other_defaults


class SignatureArgumentMixin(metaclass=abc.ABCMeta):
    def __init__(self, *, sig_type=None, sig_exclude=None, **kwargs):
        super().__init__(**kwargs)

        if sig_exclude is None:
            sig_exclude = []

        self._sig_type = sig_type
        self._sig_exclude = sig_exclude

    @property
    def sig_type(self):
        sig_type = self._sig_type
        if sig_type is None:
            sig_type = self.item_type
        return sig_type

    def arguments(self):
        parameters = []
        signature = self._signature()

        for name, parameter in signature.parameters.items():
            if name in self._sig_exclude:
                continue
            parameters.append(parameter)

        return signature.replace(parameters=parameters).parameters

    def _signature(self):
        return inspect.signature(self.sig_type)


class SignatureAttributeParameterMixin(SignatureArgumentMixin, metaclass=abc.ABCMeta):
    def __init__(self, ref_args=None, **kwargs):
        super().__init__(**kwargs)

        if ref_args is None:
            ref_args = []
        self.ref_args = ref_args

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
        # objects returned by :func:`inspect.signature` used below, but these are
        # potentially unresolved due to Python 3.9+'s lazily evaluation of
        # annotations (see PEP 563). Instead we use the typing module to grab the
        # resolved type, which is the way recommended by the Python docs.
        hints = get_type_hints(self.sig_type)

        values = self._parameter_values(adapter, obj)
        parameters = self.arguments().values()
        dump_parameters = {}
        for param, value in zip(parameters, values):
            ref_name = param.name
            if param.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
                ref_name = f"*{ref_name}"

            if ref_name in self.ref_args:
                assert isinstance(value, Parameter)
                LOGGER.debug(
                    f"dumping parameter {repr(value)} by reference as it represents a "
                    f"target"
                )
                reference = True
            else:
                reference = False

            dump_parameters[param.name] = ParameterDump(
                param.name,
                value,
                default=param.default,
                kind=param.kind,
                annotation=hints.get(param.name),
                reference=reference,
            )

        return dump_parameters

    def _parameter_values(self, adapter, obj):
        values = []

        for arg, param in self.arguments().items():
            name = param.name

            try:
                # Try to get the attribute value.
                value = getattr(obj, name)
            except AttributeError as e:
                expected_attrib = f"{obj.__class__.__name__}.{name}"
                error_msg = (
                    f"Error while generating parameter {repr(name)} from {repr(obj)} "
                    f"for instruction {repr(adapter.full_name)}. The adapter for this "
                    f"object, {repr(adapter)}, specifies that parameters should be "
                    f"generated by looking for attributes or properties in the object "
                    f"corresponding to the names of the arguments in the constructor "
                    f"signature, {repr(self.sig_type)}; yet, no attribute "
                    f"{repr(expected_attrib)} was found. To fix this, ensure that this "
                    f"attribute or property is defined, or specify a different type of "
                    f"{ItemDumper.__name__} class as the 'getter' for the directive in "
                    f"the language specification."
                )

                raise NotImplementedError(error_msg) from e

            values.append(value)

        return values


class DocstringGetterMixin(metaclass=abc.ABCMeta):
    def __init__(self, *, doc_type=None, **kwargs):
        super().__init__(**kwargs)
        self._doc_type = doc_type

    @property
    def doc_type(self):
        doc_type = self._doc_type
        if doc_type is None:
            doc_type = self.item_type
        return doc_type

    @property
    def docstring(self):
        return inspect.getdoc(self.doc_type)


class ElementDumper(SignatureAttributeParameterMixin, ItemDumper):
    """An object that when called returns the parameters and values that should be
    dumped to represent an object in KatScript."""

    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self", "name"],
            **kwargs,
        )

    def __call__(self, adapter, model):
        """Get element dump object(s) from `model`.

        This is similar to :func:`inspect.signature`, but returns resolved annotations
        and detects when there is a getter proxy defined.

        Parameters
        ----------
        adapter : :class:`.ItemAdapter`
            The adapter corresponding to this getter.

        model : :class:`.Model`
            The model from which to dump element(s) of this type.

        Yields
        ------
        :class:`.ElementDump`
            Object containing a mapping of keyword argument names to
            :class:`.ParameterDump` objects and whether they are all default values.
        """
        for element in model.get_elements_of_type(self.item_type):
            parameters = self.dump_parameters(adapter, element)

            yield ElementDump(
                element=element,
                adapter=adapter,
                parameters=parameters,
                # The only element that is in a model by default is Fsig, which is
                # handled separately.
                is_default=False,
            )


@dataclass
class ElementDump:
    """A set of parameters and whether they are defaults."""

    element: ModelElement
    adapter: ItemAdapter
    parameters: Union[List[ParameterDump], List[List[ParameterDump]]]
    is_default: bool


class AnalysisDumper(SignatureAttributeParameterMixin, ItemDumper):
    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self"],
            **kwargs,
        )

    def __call__(self, adapter, model):
        # Only yield something if the analysis is an exact type match.
        if model.analysis is None or type(model.analysis) is not self.item_type:
            return

        parameters = self.dump_parameters(adapter, model.analysis)

        yield AnalysisDump(
            analysis=model.analysis,
            adapter=adapter,
            parameters=parameters,
            is_default=False,  # There is no default analysis in models.
        )


@dataclass
class AnalysisDump:
    """A set of parameters and whether they are defaults."""

    analysis: Any  # FIXME: We should have an Analysis type.
    adapter: ItemAdapter
    parameters: Union[List[ParameterDump], List[List[ParameterDump]]]
    is_default: bool

    @property
    def item_name(self):
        return self.analysis.__class__.__name__


class ElementFactory(ItemFactory):
    def __init__(self, last=False, **kwargs):
        super().__init__(**kwargs)
        self.last = last

    def __call__(self, *args, **kwargs):
        return self.item_type(*args, **kwargs)


class ElementSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self", "name"],
            **kwargs,
        )

    def __call__(self, model, item):
        model.add(item)


class AnalysisFactory(ItemFactory):
    def __call__(self, *args, **kwargs):
        return self.item_type(*args, **kwargs)


class AnalysisSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self"],
            **kwargs,
        )

    def __call__(self, model, item):
        model.analysis = item


class ElementSyntaxMixin(SignatureArgumentMixin, metaclass=abc.ABCMeta):
    def argument_syntax(self, unbuilder, optional_as_positional):
        parameters = self.arguments()
        has_var_positional = False
        has_var_keyword = False
        pieces = []
        for name, param in parameters.items():
            kind = param.kind

            if kind is inspect.Parameter.VAR_POSITIONAL:
                # We add these as special syntax below.
                has_var_positional = True
                continue
            elif kind is inspect.Parameter.VAR_KEYWORD:
                # We add these as special syntax below.
                has_var_keyword = True
                continue
            elif kind is inspect.Parameter.POSITIONAL_OR_KEYWORD:
                if optional_as_positional or param.default is param.empty:
                    kind = inspect.Parameter.POSITIONAL_ONLY
                else:
                    kind = inspect.Parameter.KEYWORD_ONLY

            if kind is inspect.Parameter.POSITIONAL_ONLY:
                # Add a delimiter from the last piece if required.
                piece = f" {name}"
            else:
                default = unbuilder.unbuild(param.default)
                piece = f"{{ {name}={default}}}"

            pieces.append(piece)

        if has_var_positional:
            piece = "{ *args}" if pieces else "{*args}"
            pieces.append(piece)
        if has_var_keyword:
            piece = "{ **kwargs}" if pieces else "{**kwargs}"
            pieces.append(piece)

        return pieces

    def _syntax(self, item_name, unbuilder, optional_as_positional):
        arguments = self.argument_syntax(
            unbuilder, optional_as_positional=optional_as_positional
        )
        return f"{item_name} name{''.join(arguments)}"


class FunctionalSyntaxMixin(SignatureArgumentMixin, metaclass=abc.ABCMeta):
    def argument_syntax(self, unbuilder, optional_as_positional):
        parameters = self.arguments()
        has_var_positional = False
        has_var_keyword = False
        pieces = []
        for name, param in parameters.items():
            kind = param.kind

            if kind is inspect.Parameter.VAR_POSITIONAL:
                # We add these as special syntax below.
                has_var_positional = True
                continue
            elif kind is inspect.Parameter.VAR_KEYWORD:
                # We add these as special syntax below.
                has_var_keyword = True
                continue
            elif kind is inspect.Parameter.POSITIONAL_OR_KEYWORD:
                if optional_as_positional or param.default is param.empty:
                    kind = inspect.Parameter.POSITIONAL_ONLY
                else:
                    kind = inspect.Parameter.KEYWORD_ONLY

            if kind is inspect.Parameter.POSITIONAL_ONLY:
                # Add a delimiter from the last piece if required.
                piece = f", {name}" if pieces else name
            else:
                default = unbuilder.unbuild(param.default)
                piece = f"{name}={default}"
                # Add a delimiter from the last piece if required.
                piece = f"{{, {piece}}}" if pieces else f"{{{piece}}}"

            pieces.append(piece)

        if has_var_positional:
            piece = "{, *args}" if pieces else "{*args}"
            pieces.append(piece)
        if has_var_keyword:
            piece = "{, **kwargs}" if pieces else "{**kwargs}"
            pieces.append(piece)

        return pieces

    def _syntax(self, item_name, unbuilder, optional_as_positional):
        arguments = self.argument_syntax(
            unbuilder, optional_as_positional=optional_as_positional
        )
        return f"{item_name}({''.join(arguments)})"


class ElementDocumenter(DocstringGetterMixin, ElementSyntaxMixin, ItemDocumenter):
    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self", "name"],
            **kwargs,
        )


class AnalysisDocumenter(DocstringGetterMixin, FunctionalSyntaxMixin, ItemDocumenter):
    def __init__(self, *, item_type, **kwargs):
        super().__init__(
            item_type=item_type,
            sig_type=item_type.__init__,
            sig_exclude=["self"],
            **kwargs,
        )


class CommandMethodSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, *, sig_exclude=("self",), **kwargs):
        super().__init__(sig_exclude=sig_exclude, **kwargs)

    def __call__(self, model, argskwargs):
        args, kwargs = argskwargs
        self.item_type(model, *args, **kwargs)


class CommandMethodDocumenter(
    DocstringGetterMixin, FunctionalSyntaxMixin, ItemDocumenter
):
    def __init__(self, *, sig_exclude=("self",), **kwargs):
        super().__init__(sig_exclude=sig_exclude, **kwargs)


class CommandPropertyDumper(SignatureArgumentMixin, ItemDumper):
    def __init__(self, *, item_type, default=inspect.Parameter.empty, **kwargs):
        assert isinstance(item_type, property)

        # The sig_type is the setter because we use the setter to add metadata to the
        # ParameterDump below.
        super().__init__(
            item_type=item_type,
            sig_type=item_type.fset,
            sig_exclude=("self",),
            **kwargs,
        )
        self._prop_default = default

    def __call__(self, adapter, model):
        empty = inspect.Parameter.empty
        arguments = self.arguments()
        assert len(arguments) == 1
        argument = next(iter(arguments.values()))

        if self._prop_default is not empty:
            if argument.default is not empty and self._prop_default != argument.default:
                raise RuntimeError(
                    f"default specified in spec, {repr(self._prop_default)}, differs "
                    f"from that specified in the property setter, "
                    f"{repr(argument.default)}"
                )

            default = self._prop_default
        else:
            default = argument.default

        parameter = ParameterDump(
            argument.name,
            self.item_type.fget(model),
            default=default,
            kind=argument.kind,
        )

        yield CommandDump(
            adapter=adapter,
            parameters={argument.name: parameter},
            is_default=parameter.is_default,
        )


class CommandPropertyDocumenter(CommandMethodDocumenter):
    def __init__(self, *, item_type, **kwargs):
        assert isinstance(item_type, property)
        super().__init__(
            item_type=item_type,
            sig_type=item_type.fset,
            doc_type=item_type.fset,
            **kwargs,
        )


class CommandPropertySetter(CommandMethodSetter):
    def __init__(self, *, item_type, **kwargs):
        assert isinstance(item_type, property)
        super().__init__(item_type=item_type, **kwargs)

    def __call__(self, model, argskwargs):
        args, kwargs = argskwargs
        self.item_type.fset(model, *args, **kwargs)


@dataclass
class CommandDump:
    """A set of parameters and whether they are defaults."""

    adapter: ItemAdapter
    parameters: Union[List[ParameterDump], List[List[ParameterDump]]]
    is_default: bool

    @property
    def item_name(self):
        return self.adapter.full_name
