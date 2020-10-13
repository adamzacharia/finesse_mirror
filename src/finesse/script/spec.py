"""Kat script specification.

This module defines the kat script instructions and their adapters to convert to and from model
objects/fields.
"""

import abc
from enum import Flag, auto
from collections import defaultdict
from dataclasses import dataclass
from string import Template
from inspect import Parameter as SigParameter, signature, isclass
from difflib import get_close_matches
from collections.abc import Iterable
import logging
import numpy as np
from .exceptions import NamespaceNotFoundError, FieldAmbiguousError
from .. import Model, components, detectors, gaussian, locks, element
from ..components import mechanical, electronics
from ..components.ligo import suspensions as ligo
from ..analysis import actions
from ..analysis import noise
from ..element import Parameter, ParameterRef, Constant, Operation
from ..utilities.misc import Singleton
from ..frequency import Fsig

LOGGER = logging.getLogger(__name__)


@dataclass
class ParsedStatement:
    """Container for parsed statements.

    Statements are top level instructions, e.g. commands, elements or the analysis tree.

    Parameters
    ----------
    namespace : str
        The namespace.

    field : str
        The field.

    args : tuple
        The positional arguments.

    kwargs : dict
        The keyword arguments.

    lineno : int
        The line number.

    user_defined_namespace : bool
        Whether the namespace was explicitly defined by the user (True) or resolved from the field
        (False).
    """

    namespace: str
    field: str
    args: tuple
    kwargs: dict
    lineno: int
    user_defined_namespace: bool

    @property
    def node_name(self):
        """Unique name to use as the AST node."""
        if self.fixed_field and not self.adapter.singular:
            # This is a command that can be specified multiple times, but has no name so we can't
            # use that as a unique node name. Append the line number instead.
            return f"{self.field}_{self.lineno}"

        return self.field

    @property
    def user_instruction(self):
        """The full instruction as specified by the user in the script.

        This is used in error messages when referring to what the user wrote.

        Note: whitespace is normalised.

        Examples
        --------
        "laser l1" returns "laser l1"

        "lambda" returns "lambda"

        "model lambda" returns "model lambda"
        """
        pieces = [self.field]

        if self.user_defined_namespace:
            pieces.insert(0, self.namespace)

        return " ".join([piece for piece in pieces])

    @property
    def user_directive(self):
        """The first/both part(s) of user's instruction depending on adapter type.

        This is used in error messages when an error occurs with an instruction (e.g. with its
        parameters).

        Note: whitespace is normalised.

        Examples
        --------
        "laser l1" returns "laser"

        "lambda" returns "lambda"

        "model lambda" returns "model lambda"
        """
        if self.fixed_field:
            return self.user_instruction

        return self.namespace

    @property
    def adapter(self):
        namespace = self.namespace

        if namespace is None:
            namespace = KatSpec().resolve_namespace(self.field)

        return KatSpec().namespace_field_adapter(namespace, self.field)

    @property
    def fixed_field(self):
        """Whether this statement refers to a fixed field adapter."""
        return KatSpec().is_fixed_field_adapter(self.adapter)

    @classmethod
    def nested_from_statement(cls, statement, nested_name, nested_args, nested_kwargs):
        """Create a nested statement from the parent statement."""
        return cls(
            statement.namespace,  # Use the parent's namespace.
            nested_name,
            nested_args,
            nested_kwargs,
            statement.lineno,
            False,  # Nested statements cannot have their namespace explicitly defined.
        )

    @property
    def only_argument(self):
        """Check that a single arg or kwarg was specified, and return it."""
        if len(self.args) + len(self.kwargs) != 1:
            raise ValueError(f"Exactly 1 argument must be specified for {self!s}")
        return self.args[0] if self.args else self.kwargs.popitem()[1]

    def flattened_params(self):
        return self._flatten(self.args, self.kwargs)

    def _flatten(self, args, kwargs):
        """Flatten sub-items from args and kwargs depth-first."""
        if isinstance(args, tuple):
            # This is probably nested arguments in an analysis statement.
            yield from self._flatten(*args)
        else:
            for arg in args:
                if isinstance(arg, tuple):
                    yield from self._flatten(*arg)
                else:
                    yield arg

        if isinstance(kwargs, tuple):
            # This is probably nested arguments in an analysis statement.
            yield from self._flatten(*kwargs)
        else:
            for arg in kwargs.values():
                if isinstance(arg, tuple):
                    yield from self._flatten(*arg)
                else:
                    yield arg


class TemplateSpec(Flag):
    """Template specification flags.

    This defines the settings to use to generate kat script or syntax, allowing configuration of
    single- or multi-line mode and the display of optional arguments in either positional or keyword
    form.
    """

    STANDARD = 0  # equivalent to ~KWARGS | ~MULTILINE
    KWARGS = auto()
    MULTILINE = auto()


def _value_is_none(value):
    """Check if the value is None, supporting Parameter objects."""
    return value is None or (hasattr(value, "value") and value.value is None)


def _to_multiline(args, indent_level=0):
    """Convert arg list to multi-line arg string."""
    args = [arg.strip() for arg in args]
    indent = " " * 4
    outer_indent = indent * indent_level
    inner_indent = outer_indent + indent
    multi_args = f"\n{inner_indent}".join(args)
    return f"(\n{inner_indent}{multi_args}\n{outer_indent})"


class InstructionAdapter(metaclass=abc.ABCMeta):
    """Adapter defining a kat script instruction and how it maps to a type.

    This encapsulates the required information to take a kat script instruction and generate a
    corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...` instruction) and to
    dump that Python object back to kat script.

    This is an abstract class that should be subclassed. Concrete child classes should implement the
    `apply` and `_script_template_substitutions` methods and may choose to also override other
    methods such as `_is_dumpable_given_values` or `_katify_value`.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    ptype : type
        The Python type this instruction interacts with. This is used to build Python objects for
        elements, analyses, etc., and to set values in the model for commands. It is also used as
        the source for the supported parameters and documentation for kat script dumping and syntax
        documentation.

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
        ``"winit": (("w0", SigParameter.POSITIONAL_OR_KEYWORD), {})``.

        It is also possible to proxy variadic arguments to different fields. For example, the
        following entry would remap `kwargs` to the attribute `_specified_params`:
        ``"kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {})``.

        Note: when a parameter has no explict default value, the keyword-only argument `default`
        should be left out or explicitly set to :py:attr:`inspect.Parameter.empty`.

    can_parse : bool, optional
        Whether the instruction can be parsed from kat script; defaults to True.

    can_unparse : bool, optional
        Whether the corresponding Python object can be represented in kat script; defaults to True.

    singular : bool, optional
        Whether the instruction can only be specified once per script with the same field; defaults
        to True.

    Raises
    ------
    ValueError
        If names sequence has less than 1 entry.
    """

    # Supported syntax variations for this instruction. These are used to generate both kat script
    # and syntax for use in documentation.
    TEMPLATES = {
        # Optional arguments in positional form; single-line.
        TemplateSpec.STANDARD: Template("$namespace $field $pos_args"),
        # Optional arguments in positional form; multi-line.
        TemplateSpec.MULTILINE: Template("$namespace $field $pos_args_multi"),
        # Optional arguments in keyword form; single-line.
        TemplateSpec.KWARGS: Template("$namespace $field $key_args"),
        # Optional arguments in keyword form; multi-line.
        TemplateSpec.KWARGS
        | TemplateSpec.MULTILINE: Template("$namespace $field $key_args_multi"),
    }

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.KWARGS

    def __init__(
        self,
        names,
        ptype,
        callspec,
        arg_proxy_map=None,
        can_parse=True,
        can_unparse=True,
        singular=True,
    ):
        if isinstance(names, str):
            names = [names]

        if len(names) < 1:
            raise ValueError("At least one alias must be specified in 'names'")

        self.names = names
        self.ptype = ptype

        # Ensure default keys are present.
        self.callspec = {**{"exclude": []}, **callspec}

        self._arg_proxy_map = arg_proxy_map
        self.can_parse = can_parse
        self.can_unparse = can_unparse
        self.singular = singular

    @property
    def full_name(self):
        return self.names[0]

    @property
    def short_name(self):
        return self.names[-1]

    @abc.abstractmethod
    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        This is called by the parser to create or set the Python equivalent to the kat script
        instruction. No particular call signature is enforced and should be determined by the
        situation in which this object is used.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        raise NotImplementedError

    def get(self, container, parameter):
        """The "getter" for the equivalent Python type.

        This is called by the generator to get the `parameter` value in the `container`. For
        instance, this gets the `P` attribute from a :class:`.Laser` instance during the dumping of
        a `laser` instruction.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands such as `modes` this
            is a :class:`.Model`, whereas for elements such as a laser this is some instance of
            :class:`.ModelElement`.

        parameter : str
            The parameter to get.

        Returns
        -------
        The requested field value.
        """
        return getattr(container, parameter)

    @property
    def docstring_type(self):
        """Type to use to get the Python object's docstring.

        Notes
        -----
        This assumes that classes contain the documentation for the __init__ method, in line with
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

        if isclass(signature_type):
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
    def signature_type_nargs(self):
        """Number of positional arguments in the constructor."""
        return len(self.signature_positional_args)

    @property
    def signature_type_extra_nargs(self):
        return len(self.signature_type_excluded_args)

    @property
    def signature_parameters(self):
        """Ordered mapping of the Python object's supported parameters.

        The excluded arguments in `callspec` are removed from the parameters found from the Python
        object's signature.

        Returns
        -------
        dict
            A mapping of parameter names to :py:class:`inspect.Parameter` objects.
        """
        params = dict(signature(self.signature_type).parameters)

        # Remove the excluded args.
        for key in self.signature_type_excluded_args:
            params.pop(key)

        return params

    @property
    def signature_positional_args(self):
        """Ordered mapping of the Python object's supported positional parameters."""
        return {
            name: param
            for name, param in self.signature_parameters.items()
            if param.kind
            in (SigParameter.POSITIONAL_ONLY, SigParameter.POSITIONAL_OR_KEYWORD)
        }

    @property
    def signature_keyword_args(self):
        """Ordered mapping of the Python object's supported keyword parameters."""
        return {
            name: param
            for name, param in self.signature_parameters.items()
            if param.kind
            in (SigParameter.POSITIONAL_OR_KEYWORD, SigParameter.KEYWORD_ONLY)
        }

    @property
    def _dump_parameters(self):
        """The attributes to dump when generating kat script for the corresponding Python object.

        This is the same as :meth:`.InstructionAdapter.signature_parameters` unless a dump map has
        been specified in this adapter's constructor, in which case only that map is used.

        Returns
        -------
        dict
            Ordered mapping of argument names to :py:class:`parameters <inspect.Parameter>` objects.
        """
        if self._arg_proxy_map is None:
            return self.signature_parameters

        LOGGER.debug(
            f"Dumping only the attributes defined in argument proxy map for {self!r}"
        )

        return {
            proxy_argument: SigParameter(*args, **kwargs)
            for proxy_argument, (args, kwargs) in self._arg_proxy_map.items()
        }

    def _param_values(self, container):
        """A mapping of parameters to their values as supported by the Python object.

        Where a `container` supports variadic arguments, i.e. `*args` and `**kwargs`, it must
        implement corresponding `args` and `kwargs` attributes.

        Where a parameter value is either `None` or a :class:`~finesse.element.Parameter` with
        value `None` and the parameter's default value is also `None`, the parameter is not
        included in the mapping unless `include_empty` is set to `True`.

        Parameters
        ----------
        container : :py:class:`object`
            The Python object that contains this instruction's parameters.

        Returns
        -------
        dict
            A mapping of parameter names to corresponding tuples containing the value from
            `container` and the :py:class:`.signature.Parameter` for that argument.

        Raises
        ------
        Exception
            When the signature of `container` contains a variadic argument `args` or `kwargs` but
            does not contain a corresponding `args` or `kwargs` attribute.
        """
        params = self._dump_parameters
        values = {}

        for arg, param in params.items():
            try:
                # Use the parameter name to get the corresponding attribute value, to facilitate the
                # use of proxy arguments defined via :attr:`.InstructionAdapter.dump_map`.
                value = self.get(container, param.name)
            except AttributeError as e:
                if param.kind in (
                    SigParameter.VAR_POSITIONAL,
                    SigParameter.VAR_KEYWORD,
                ):
                    raise Exception(
                        f"The callable for the instruction '{self.full_name}' has variadic "
                        f"argument '{param.name}' but its container, {container!r}, has no "
                        f"corresponding attribute {container.__class__.__name__}.{param.name}. "
                        f"This attribute is required in order to allow generation of kat script "
                        f"for '{self.full_name}'. Alternatively, a dump map can be specified for "
                        f"the instruction adapter for {self.full_name} to define a proxy attribute "
                        f"to use instead of '{param.name}'."
                    ) from e
                else:
                    raise

            # Use the arg as the key, since this may be different to the parameter name that we use
            # to retrieve the value with in the case of proxy arguments defined via
            # :attr:`.InstructionAdapter.dump_map`.
            values[arg] = value, param

        return values

    def _is_dumpable_given_values(self, param_values):
        """Hook to allow subclasses to skip the dump of a command given the provided values.

        Parameters
        ----------
        param_values : dict
            Mapping of parameters to their values as supported by the Python object.

        Returns
        -------
        bool
            Whether to dump this instruction or not.
        """
        return True

    def script(self, container, template_flags=None, **kwargs):
        """Given the supplied container, return the kat script lines that represent this command.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands, this is a
            :class:`.Model`, and for elements this can be e.g. :class:`.Laser`.

        template_flags, optional
            The template flags. If not specified, the template options are determined by the adapter
            type.

        Other Parameters
        ----------------
        full : bool, optional
            Include values for all arguments, including values that are set to the default; defaults
            to False.

        indent_level : int, optional
            The indent level; defaults to 0. Used for nested analyses.

        add_namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Returns
        -------
        str
            The script.
        None
            If the container in its current state has no kat script representation.
        """
        if not self.can_unparse:
            LOGGER.debug(
                f"Ignoring {self} script generation due to can_unparse setting"
            )
            return

        if template_flags is None:
            template_flags = self.DEFAULT_TEMPLATE_SPEC

        # The raw (un-dereferenced) parameter values.
        param_values = self._param_values(container)

        if not self._is_dumpable_given_values(param_values):
            LOGGER.debug(f"Skipping dump of {self.full_name}")
            return

        template = self.TEMPLATES[template_flags]
        substitutions = self._script_template_substitutions(
            container, param_values=param_values, **kwargs
        )

        return self._substitute(template, substitutions)

    def syntax(self, template_flags=None, **kwargs):
        """Get the kat script syntax that represents this command.

        Parameters
        ----------
        template_flags, optional
            The template flags. If not specified, the template options are determined by the adapter
            type.

        Other Parameters
        ----------------
        full : bool, optional
            Use long form names.

        add_namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Returns
        -------
        str
            The syntax.
        None
            If the container in its current state has no kat script representation.
        """
        if not self.can_parse:
            LOGGER.debug(f"Ignoring {self} syntax generation due to can_parse setting")
            return

        if template_flags is None:
            template_flags = self.DEFAULT_TEMPLATE_SPEC

        template = self.TEMPLATES[template_flags]
        substitutions = self._syntax_template_substitutions(**kwargs)

        return self._substitute(template, substitutions)

    def _substitute(self, template, substitutions):
        """Substitute key-value mapping into a kat script template."""
        script = template.substitute(substitutions)
        return script.strip()

    @abc.abstractmethod
    def _script_template_substitutions(
        self, container, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templaktes."""
        raise NotImplementedError

    @abc.abstractmethod
    def _syntax_template_substitutions(self, add_namespace=True, full=False):
        """The substitution mapping for syntax templates."""
        raise NotImplementedError

    def _build_script_param_mapping(self, param_values, full, indent_level):
        """Build script parameter substitution mapping.

        This inspects the signature_type signature and returns four forms of the equivalent Python
        object's arguments. Positional-only arguments are always given as values, and keyword-only
        arguments are always given as key-values. The forms determine how the positional-or-keyword
        arguments are handled:

            pos_args
                Optional arguments as values.

            pos_args_multi
                Optional arguments as values, in multi-line mode.

            key_args
                Optional arguments as key-values.

            key_args_multi
                Optional arguments as key-values, in multi-line mode.

        Parameters
        ----------
        param_values : dict
            Mapping from parameter names to the values they have in the Python object.

        full : bool
            Include values for all arguments, including values that are set to the default.

        indent_level : int, optional
            The indent level; defaults to 0. Used for nested analyses.

        Returns
        -------
        dict
            The mapping from the argument forms to their respective kat script strings.
        """

        def arg_value_is_default(value, parameter):
            """Check if an argument value is the default for its function."""
            if isinstance(value, Parameter):
                value = value.value

            try:
                return bool(value == parameter.default)
            except ValueError:
                try:
                    return all(value == parameter.default)
                except ValueError:
                    pass

            # Assume not default.
            return False

        def reject_defaults(parameters):
            final = []
            found_non_default_positional = False

            # Loop in reverse so we can reject default positional arguments at the end.
            for value, is_keyword, is_default in reversed(parameters):
                if is_default:
                    if is_keyword:
                        LOGGER.debug(
                            f"Skipping keyword argument '{value}' because it is default."
                        )
                        continue
                    elif not found_non_default_positional:
                        LOGGER.debug(
                            f"Skipping positional argument '{value}' because it is default and "
                            f"has no following non-default positional arguments."
                        )
                        continue
                elif not is_keyword:
                    found_non_default_positional = True

                final.append(value)

            return list(reversed(final))

        # Lists of (value, is_keyword, is_default), where is_default specifies that the value is
        # equal to the function argument's default.
        optional_as_positional = []
        optional_as_keyword = []

        for arg, (raw_value, parameter) in param_values.items():
            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument. They are never default.
                values = [
                    (self._katify_value(var_value, full, indent_level), False, False)
                    for var_value in raw_value
                ]

                optional_as_positional.extend(values)
                optional_as_keyword.extend(values)
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument. They are never default.
                key_values = [
                    (
                        f"{var_key}={self._katify_value(var_value, full, indent_level)}",
                        True,
                        False,
                    )
                    for var_key, var_value in raw_value.items()
                ]

                optional_as_positional.extend(key_values)
                optional_as_keyword.extend(key_values)
            else:
                is_default = arg_value_is_default(raw_value, parameter)

                # Dereference any parameter/port/node/etc. references.
                value = self._katify_value(raw_value, full, indent_level)

                pos_value = (value, False, is_default)
                key_value = (f"{arg}={value}", True, is_default)

                if parameter.kind == SigParameter.POSITIONAL_ONLY:
                    optional_as_positional.append(pos_value)
                    optional_as_keyword.append(pos_value)
                elif parameter.kind == SigParameter.KEYWORD_ONLY:
                    optional_as_positional.append(key_value)
                    optional_as_keyword.append(key_value)
                else:
                    optional_as_positional.append(pos_value)
                    optional_as_keyword.append(key_value)

        if not full:
            # Remove default parameter values.
            optional_as_positional = reject_defaults(optional_as_positional)
            optional_as_keyword = reject_defaults(optional_as_keyword)
        else:
            optional_as_positional = [value for value, _, _ in optional_as_positional]
            optional_as_keyword = [value for value, _, _ in optional_as_keyword]

        return {
            "pos_args": " ".join(optional_as_positional),
            "pos_args_multi": _to_multiline(optional_as_positional, indent_level),
            "key_args": " ".join(optional_as_keyword),
            "key_args_multi": _to_multiline(optional_as_keyword, indent_level),
        }

    def _build_syntax_param_mapping(self):
        """Build syntax argument substitution mapping.

        This inspects the signature_type signature and returns four forms of the equivalent Python
        object's syntax. Positional-only arguments are always given as argument names, and
        keyword-only arguments are always given as argument name-default pairs. The forms determine
        how the positional-or-keyword arguments are handled:

            pos_args
                Optional arguments as names.

            pos_args_multi
                Optional arguments as names, in multi-line mode.

            key_args
                Optional arguments as name-defaults.

            key_args_multi
                Optional arguments as name-defaults, in multi-line mode.

        Returns
        -------
        dict
            The mapping from the argument forms to their respective syntax representations.
        """
        # Lists of parameters in positional and keyword form.
        optional_as_positional = []
        optional_as_keyword = []

        for arg, parameter in self._dump_parameters.items():
            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument.
                value = "arg1{ arg2{ arg3{ ...}}}"

                optional_as_positional.append(value)
                optional_as_keyword.append(value)
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument.
                value = "{kwarg=value} {...}"

                optional_as_positional.append(value)
                optional_as_keyword.append(value)
            else:
                default = self._katify_value(
                    parameter.default, full=True, indent_level=0
                )

                pos_value = arg

                if parameter.default is parameter.empty:
                    # The parameter does not have a default.
                    key_value = arg
                else:
                    key_value = "{" + f"{arg}={default}" + "}"

                if parameter.kind == SigParameter.POSITIONAL_ONLY:
                    optional_as_positional.append(pos_value)
                    optional_as_keyword.append(pos_value)
                elif parameter.kind == SigParameter.KEYWORD_ONLY:
                    optional_as_positional.append(key_value)
                    optional_as_keyword.append(key_value)
                else:
                    optional_as_positional.append(pos_value)
                    optional_as_keyword.append(key_value)

        return {
            "pos_args": " ".join(optional_as_positional),
            "pos_args_multi": _to_multiline(optional_as_positional),
            "key_args": " ".join(optional_as_keyword),
            "key_args_multi": _to_multiline(optional_as_keyword),
        }

    def _katify_value(self, value, full, indent_level):
        """Get the kat script for the specified value."""
        return KatSpec().katify_value(value, full=full, indent_level=indent_level)


class CommandAdapter(InstructionAdapter):
    """Adapter for commands.

    Commands always set properties of a :class:`.Model`.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    ptype : type
        The Python callable this command interacts with. This is used to set values in the model and
        as the source for the supported parameters and documentation for kat script dumping and
        syntax documentation.

    Other Parameters
    ----------------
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
        ``"winit": (("w0", SigParameter.POSITIONAL_OR_KEYWORD), {})``.

        It is also possible to proxy variadic arguments to different fields. For example, the
        following entry would remap `kwargs` to the attribute `_specified_params`:
        ``"kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {})``.

        Note: when a parameter has no explict default value, the keyword-only argument `default`
        should be left out or explicitly set to :py:attr:`inspect.Parameter.empty`.

    can_parse : bool, optional
        Whether the instruction can be parsed from kat script; defaults to True.

    can_unparse : bool, optional
        Whether the corresponding Python object can be represented in kat script; defaults to True.

    singular : bool, optional
        Whether the instruction can only be specified once per script with the same field; defaults
        to True.
    """

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.STANDARD

    def _script_template_substitutions(
        self, _, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "namespace": "model" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, add_namespace=True, full=False):
        """The substitution mapping for syntax templates."""
        return {
            "namespace": "model" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_syntax_param_mapping(),
        }

    def _is_dumpable_given_values(self, param_values):
        # Don't create script when all values are None.
        return not all(
            [_value_is_none(setting) for setting, _ in param_values.values()]
        )


class FsigCommandAdapter(CommandAdapter):
    """Adapter for the "fsig" command.

    Notes
    -----
    This technically sets a component (:class:`.finesse.frequency.Fsig`), but it's always present in
    models so this is instead implemented as a command.
    """

    def __init__(self):
        super().__init__(
            "fsig",
            Fsig,
            callspec={"exclude": ["self", "name"]},
            arg_proxy_map={"value": (("f", SigParameter.POSITIONAL_OR_KEYWORD), {}),},
        )

    def get(self, container, parameter):
        return super().get(getattr(container, "fsig"), parameter)

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        setattr(getattr(model, "fsig"), "f", statement.only_argument)


class LambdaCommandAdapter(CommandAdapter):
    """Adapter for the "lambda" command."""

    def __init__(self):
        super().__init__(
            "lambda",
            Model.lambda0,
            callspec={"exclude": ["self"]},
            arg_proxy_map={
                "value": (("lambda0", SigParameter.POSITIONAL_OR_KEYWORD), {}),
            },
        )

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        value = statement.only_argument
        setattr(model, "lambda0", value)
        setattr(model, "epsilon", value / (2 * np.pi))


class ModesCommandAdapter(CommandAdapter):
    """Adapter for the "modes" command."""

    def __init__(self):
        super().__init__(
            "modes", Model.select_modes, callspec={"exclude": ["self"]},
        )

    def get(self, container, parameter):
        return super().get(container, "modes_setting").get(parameter)

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        model.select_modes(*statement.args, **statement.kwargs)


class LinkCommandAdapter(CommandAdapter):
    """Adapter for the "link" command.

    Link commands may be specified multiple times.
    """

    def __init__(self):
        super().__init__(
            "link",
            Model.link,
            callspec={"exclude": ["self"]},
            can_unparse=False,
            singular=False,
        )

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        model.link(*statement.args, **statement.kwargs)


class StartNodeCommandAdapter(CommandAdapter):
    """Adapter for the "startnode" command."""

    def __init__(self):
        super().__init__(
            "startnode",
            Model.startnode,
            callspec={"exclude": ["self"]},
            arg_proxy_map={
                "node": (("startnode", SigParameter.POSITIONAL_OR_KEYWORD), {}),
            },
        )

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        setattr(model, statement.field, statement.only_argument)


class AnalysisAdapter(InstructionAdapter):
    """Adapter for analyses.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    ptype : type
        The analysis type this instruction builds. It is also used as the source for the supported
        parameters and documentation for kat script dumping and syntax documentation.

    Other Parameters
    ----------------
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
        ``"winit": (("w0", SigParameter.POSITIONAL_OR_KEYWORD), {})``.

        It is also possible to proxy variadic arguments to different fields. For example, the
        following entry would remap `kwargs` to the attribute `_specified_params`:
        ``"kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {})``.

        Note: when a parameter has no explict default value, the keyword-only argument `default`
        should be left out or explicitly set to :py:attr:`inspect.Parameter.empty`.

    can_parse : bool, optional
        Whether the instruction can be parsed from kat script; defaults to True.

    can_unparse : bool, optional
        Whether the corresponding Python object can be represented in kat script; defaults to True.

    singular : bool, optional
        Whether the instruction can only be specified once per script with the same field; defaults
        to True.
    """

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.MULTILINE

    def __init__(self, names, ptype, **kwargs):
        super().__init__(
            names, ptype, callspec={"exclude": ["self"]}, **kwargs,
        )

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        root_action = self._recursively_build_action(statement)
        setattr(model, "analysis", root_action)

    @classmethod
    def _recursively_build_action(cls, statement):
        spec = KatSpec()

        action_type = spec.actions[statement.field]

        # Ensure args and kwargs are mutable.
        args = list(statement.args)
        kwargs = dict(statement.kwargs)

        for index, arg in enumerate(args):
            if isinstance(arg, tuple) and arg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = arg
                args[index] = cls._recursively_build_action(
                    ParsedStatement.nested_from_statement(
                        statement, nested_name, nested_args, nested_kwargs
                    )
                )

        for key, kwarg in kwargs.items():
            if isinstance(kwarg, tuple) and kwarg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = kwarg
                kwargs[key] = cls._recursively_build_action(
                    ParsedStatement.nested_from_statement(
                        statement, nested_name, nested_args, nested_kwargs
                    )
                )

        try:
            action = action_type(*args, **kwargs)
        except Exception as e:
            # The constructor call was invalid. Add the current statement to the exception so an
            # error handler can figure out the correct line.
            e.statement = statement

            raise e

        return action

    def _script_template_substitutions(
        self, _, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "namespace": "analysis" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, add_namespace=True, full=False):
        """The substitution mapping for syntax templates."""
        return {
            "namespace": "analysis" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_syntax_param_mapping(),
        }

    def _katify_value(self, value, full, indent_level):
        """Get the kat script for the specified value."""
        if isinstance(value, Parameter):
            # Parameters are dumped by name in analyses.
            return value.full_name

        return super()._katify_value(value, full, indent_level)


class ElementAdapter(InstructionAdapter):
    """Adapter for elements.

    Elements always get from and set to a :class:`.Model`.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    ptype : type
        The element type this instruction builds. It is also used as the source for the supported
        parameters and documentation for kat script dumping and syntax documentation.

    Other Parameters
    ----------------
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
        ``"winit": (("w0", SigParameter.POSITIONAL_OR_KEYWORD), {})``.

        It is also possible to proxy variadic arguments to different fields. For example, the
        following entry would remap `kwargs` to the attribute `_specified_params`:
        ``"kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {})``.

        Note: when a parameter has no explict default value, the keyword-only argument `default`
        should be left out or explicitly set to :py:attr:`inspect.Parameter.empty`.

    can_parse : bool, optional
        Whether the instruction can be parsed from kat script; defaults to True.

    can_unparse : bool, optional
        Whether the corresponding Python object can be represented in kat script; defaults to True.

    singular : bool, optional
        Whether the instruction can only be specified once per script with the same field; defaults
        to True.
    """

    def __init__(self, names, ptype, **kwargs):
        super().__init__(
            names,
            ptype,
            callspec={"exclude": ["self", "name"]},
            singular=False,
            **kwargs,
        )

    def apply(self, model, statement):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        statement : ParsedStatement
            The parsed statement.
        """
        model.add(self.ptype(statement.field, *statement.args, **statement.kwargs))

    def _script_template_substitutions(
        self, container, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        if add_namespace:
            namespace = self.full_name if full else self.short_name
        else:
            namespace = ""

        return {
            "namespace": namespace,
            "field": container.name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, add_namespace=True, full=False):
        """The substitution mapping for syntax templates."""
        if add_namespace:
            namespace = self.full_name if full else self.short_name
        else:
            namespace = ""

        return {
            "namespace": namespace,
            "field": "name",
            **self._build_syntax_param_mapping(),
        }


class KatSpec(metaclass=Singleton):
    """Kat script specification.

    This defines the available instructions for the parser, and adapters that convert them to and
    from Python models. The default instructions, actions and keywords are built into public
    properties which may later be modified by users (e.g. to add support for custom commands). As
    such, these internal fields (beginning `_DEFAULT_`) should not be modified after import.

    The instance of this class is a singleton. Advanced users may wish to modify the instance to add
    support for custom components, functions and actions. These are then available for parsing and
    unparsing.

    Instructions are defined either as "variable" or "fixed" field namespaces. Elements (e.g.
    "laser" or "pd") are variable field, whereas commands (e.g. "lambda") and actions (e.g. "xaxis")
    are fixed field.

    Variable field namespaces have a parsing priority determined by the order they are defined in
    _DEFAULT_ELEMENTS or by the "priority" argument passed to
    :meth:`.KatSpec.register_variable_field_adapter`. This ensures that there is control over the
    parsing of elements that rely on others being present already, such as spaces.

    Fixed field namespaces have no explicit priority, and are always parsed *after* variable field
    namespaces.
    """

    # List of default element adapters. The names defined in the adapter are used to create
    # namespaces mapping to the adapter. The order here defines the parsing priority: earlier
    # entries high higher priority than later entries.
    _DEFAULT_ELEMENTS = [
        # Higher priority components.
        ElementAdapter(("beam_splitter", "bs"), ptype=components.Beamsplitter,),
        ElementAdapter(
            ("directional_beam_splitter", "dbs"),
            ptype=components.DirectionalBeamsplitter,
        ),
        ElementAdapter(("isolator", "isol"), ptype=components.Isolator),
        ElementAdapter(("laser", "l"), ptype=components.Laser),
        ElementAdapter("lens", ptype=components.Lens),
        ElementAdapter(("mirror", "m"), ptype=components.Mirror),
        ElementAdapter(("modulator", "mod"), ptype=components.Modulator,),
        ElementAdapter("signaldiode", ptype=components.Photodiode),
        ElementAdapter("signaldiode1", ptype=components.Photodiode1Demod),
        ElementAdapter(("variable", "var"), ptype=components.Variable),
        ElementAdapter(("amplifier", "amp"), ptype=electronics.Amplifier),
        ElementAdapter(("filter_zpk", "zpk"), ptype=electronics.ZPKFilter),
        ElementAdapter(("filter_butter", "butter"), ptype=electronics.ButterFilter),
        ElementAdapter(("filter_cheby1", "cheby1"), ptype=electronics.Cheby1Filter),
        # Lower priority components.
        ElementAdapter(("space", "s"), ptype=components.Space),
        ElementAdapter(("cavity", "cav"), ptype=components.Cavity,),
        ElementAdapter(("degree_of_freedom", "dof"), ptype=components.DegreeOfFreedom,),
        ElementAdapter("readout", ptype=components.Readout),
        # Detectors.
        ElementAdapter(
            ("amplitude_detector", "ad"), ptype=detectors.AmplitudeDetector,
        ),
        ElementAdapter(
            ("beam_property_detector", "bp"), ptype=detectors.BeamPropertyDetector,
        ),
        ElementAdapter("ccd", ptype=detectors.CCD),
        ElementAdapter("ccdline", ptype=detectors.CCDScanLine),
        ElementAdapter("ccdpx", ptype=detectors.CCDPixel),
        ElementAdapter("cp", ptype=detectors.CavityPropertyDetector),
        ElementAdapter("fcam", ptype=detectors.FieldCamera),
        ElementAdapter("fline", ptype=detectors.FieldScanLine),
        ElementAdapter("fpx", ptype=detectors.FieldPixel),
        ElementAdapter(("motion_detector", "xd"), ptype=detectors.MotionDetector,),
        ElementAdapter(("power_detector_dc", "pd"), ptype=detectors.PowerDetector,),
        ElementAdapter(
            ("power_detector_demod_1", "pd1"), ptype=detectors.PowerDetectorDemod1,
        ),
        ElementAdapter(
            ("power_detector_demod_2", "pd2"), ptype=detectors.PowerDetectorDemod2,
        ),
        ElementAdapter(
            ("quantum_noise_detector", "qd"), ptype=None,  # Not implemented yet.
        ),
        ElementAdapter(
            "quantum_shot_noise_detector", ptype=None,  # Not implemented yet.
        ),
        ElementAdapter("splitpd", ptype=detectors.SplitPD),
        ElementAdapter("free_mass", ptype=mechanical.FreeMass),
        ElementAdapter("ligo_triple", ptype=ligo.LIGOTripleSuspension),
        ElementAdapter(("signal_generator", "sgen"), ptype=components.SignalGenerator,),
        ElementAdapter(("zpk_actuator", "actuator"), ptype=electronics.ZPKNodeActuator),
        # Lock.
        ElementAdapter("lock", ptype=locks.Lock),
        # Noises.
        ElementAdapter("noise", ptype=noise.ClassicalNoise),
        # Gauss.
        ElementAdapter(
            "gauss",
            ptype=gaussian.Gauss,
            # Use the :attr:`.Gauss._specified_params` attribute to dump the `kwargs` argument.
            arg_proxy_map={
                # Same as default signature.
                "node": (("node", SigParameter.POSITIONAL_OR_KEYWORD), {}),
                # Map kwargs argument to Gauss._specified_params.
                "kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {}),
            },
        ),
    ]

    # List of default analysis adapters. The names defined in the adapter are used to create
    # "analysis" namespace fields mapping to the adapter.
    _DEFAULT_ANALYSES = [
        # Group actions.
        AnalysisAdapter("parallel", ptype=actions.Parallel),
        AnalysisAdapter("serial", ptype=actions.Serial),
        # Axes.
        AnalysisAdapter("noxaxis", ptype=actions.Noxaxis),
        AnalysisAdapter("xaxis", ptype=actions.Xaxis),
        AnalysisAdapter("x2axis", ptype=actions.X2axis),
        AnalysisAdapter("x3axis", ptype=actions.X3axis),
        # Model physics.
        AnalysisAdapter("noise_analysis", ptype=noise.NoiseAnalysis),
        AnalysisAdapter("abcd", ptype=actions.ABCD),
        AnalysisAdapter("beam_trace", ptype=actions.BeamTrace),
        # Utilities.
        AnalysisAdapter("debug", ptype=actions.Debug),
        AnalysisAdapter("plot", ptype=actions.Plot),
        AnalysisAdapter("print", ptype=actions.Printer),
        AnalysisAdapter("print_model", ptype=actions.PrintModel),
        AnalysisAdapter("print_solution", ptype=actions.PrintSolution),
        AnalysisAdapter("print_attr", ptype=actions.PrintAttr),
        AnalysisAdapter("repr_attr", ptype=actions.ReprAttr),
        AnalysisAdapter("run_locks", ptype=actions.RunLocks),
    ]

    # List of default command adapters. The names defined in the adapter are used to create "model"
    # namespace fields mapping to the adapter.
    _DEFAULT_COMMANDS = [
        FsigCommandAdapter(),
        LambdaCommandAdapter(),
        ModesCommandAdapter(),
        StartNodeCommandAdapter(),
        LinkCommandAdapter(),
    ]

    _SUPPORTED_KEYWORDS = {
        # None.
        "none",
        # HOM stuff.
        "even",
        "odd",
        "x",
        "y",
        "off",
        # Axis scales.
        "lin",
        "log",
        # Modulator types.
        "am",
        "pm",
        # Filter stuff
        "lowpass",
        "highpass",
        "bandpass",
        "bandstop",
    }

    _SUPPORTED_CONSTANTS = element.CONSTANTS

    _SUPPORTED_OPERATORS = {
        "+": element.OPERATORS["__add__"],
        "-": element.OPERATORS["__sub__"],
        "*": element.OPERATORS["__mul__"],
        "**": element.OPERATORS["__pow__"],
        "/": element.OPERATORS["__truediv__"],
        "//": element.OPERATORS["__floordiv__"],
    }

    # Built-in functions.
    _DEFAULT_FUNCTIONS = element.FUNCTIONS

    def __init__(self):
        # Modifiable specifications. These are dynamically supported by the parser.
        self.variable_field_adapters = {}
        self.fixed_field_adapters = defaultdict(dict)
        self.functions = {}

        # Fixed specifications. These require explicit parser support.
        self.constants = self._SUPPORTED_CONSTANTS
        self.keywords = self._SUPPORTED_KEYWORDS
        self.operators = self._SUPPORTED_OPERATORS

        # Variable field namespace parsing priority.
        self._variable_field_namespace_priority = {}

        # Generate the default variable field instruction map, mapping aliases to the same adapters.
        for priority, adapter in enumerate(self._DEFAULT_ELEMENTS):
            self.register_variable_field_adapter(adapter, priority)

        # Generate the default fixed field instruction map.
        for adapter in self._DEFAULT_ANALYSES:
            self.register_fixed_field_adapter("analysis", adapter)
        for adapter in self._DEFAULT_COMMANDS:
            self.register_fixed_field_adapter("model", adapter)

        for function, func in self._DEFAULT_FUNCTIONS.items():
            self._register_builtin_function(function, func)

    def katify_value(self, value, full=False, indent_level=0):
        """Convert Finesse value to string, dereferencing any model objects.

        This converts sequences to kat lists, and dereferences any references to other kat objects
        like components, ports or nodes.

        Parameters
        ----------
        value
            The object to convert to kat script.

        full : bool, optional
            Include values for all arguments in dumped actions, including values that are set to the
            default; defaults to False.

        indent_level : int, optional
            The indent level; defaults to 0. Used for nested analyses.
        """

        def constant_name(search):
            """Look up a :class:`.element.Constant` name by its instance."""
            # Check for a constant directly supported by the parser.
            for name, constant in self.constants.items():
                if search == constant:
                    return name
            # Otherwise return the constant's own representation.
            return str(search)

        if _value_is_none(value):
            value = "none"
        elif isinstance(value, str):
            if value not in self.keywords:
                value = f'"{value}"'
        elif isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, Parameter):
            value = self.katify_value(value.value, full=full, indent_level=indent_level)
        elif isinstance(value, ParameterRef):
            value = f"&{value.name}"
        elif isinstance(value, (components.Port, components.Node)):
            value = value.full_name
        elif isinstance(value, Constant):
            # Convert constant to kat script equivalent.
            value = constant_name(value)
        elif isinstance(value, Operation):
            # This is an Operation.
            sargs = (
                self.katify_value(arg, full=full, indent_level=indent_level)
                for arg in value.args
            )

            if value.name in self.operators:
                # This is an operation in the form x*y. Add brackets to ensure precedence is
                # respected.
                value = "(" + f"{value.name}".join(sargs) + ")"
            else:
                # This is a function in the form func(...).
                sarglist = ", ".join(sargs)
                value = f"{value.name}({sarglist})"
        elif isinstance(value, actions.Action):
            adapter = self.fixed_field_adapter_by_ptype("analysis", value.__class__)
            value = adapter.script(
                value, add_namespace=False, full=full, indent_level=indent_level + 1
            )
        elif isinstance(value, Iterable):
            # Call recursively until we get a string. This will stringify lists, numpy arrays, etc.
            piecelist = ", ".join(
                self.katify_value(piece, full=full, indent_level=indent_level)
                for piece in value
            )
            value = f"[{piecelist}]"
        else:
            # Floats, etc.
            value = str(value)

        return value

    @property
    def reserved_strings(self):
        """All reserved strings. Primarily useful for tests."""
        return list(self.keywords) + list(self.constants)

    def register_variable_field_adapter(self, adapter, priority=None, overwrite=False):
        """Add adapter for a variable-field namespace.

        A variable-field namespace is one that can have any value as its field. For example, a
        laser can have any field name, e.g. "laser l1".

        Parameters
        ----------
        adapter : :class:`.InstructionAdapter`
            The instruction adapter.

        priority : int or str, optional
            The priority with which to parse this element. Lower numbers denote higher priority,
            with the number representing the index in :attr:`.KatScript.variable_field_adapters`.
            The priority can alternatively be specified as "highest" or "lowest", which makes the
            priority the highest or lowest of the adapters registered so far. Defaults to "lowest".

        overwrite : bool, optional
            Overwrite adapter with the same name, if present. Defaults to False.
        """
        if (
            priority is None
            or hasattr(priority, "casefold")
            and priority.casefold() == "lowest"
        ):
            priority = max(self._variable_field_namespace_priority.values()) + 1
        elif hasattr(priority, "casefold") and priority.casefold() == "highest":
            priority = min(self._variable_field_namespace_priority.values()) - 1

        names = adapter.names

        for name in names:
            if name in self.variable_field_adapters:
                if overwrite:
                    LOGGER.info(
                        f"Overwriting existing namespace '{name}' with {adapter}"
                    )

                    # Remove the existing name from the priority list.
                    del self._variable_field_namespace_priority[name]
                else:
                    raise KeyError(
                        f"Namespace '{name}' from {adapter} already exists. If you intend to "
                        f"overwrite the existing definition, set overwrite=True."
                    )

            self.variable_field_adapters[name] = adapter
            self._variable_field_namespace_priority[name] = priority

    def register_fixed_field_adapter(self, namespace, adapter, overwrite=False):
        """Add adapter for a fixed-field namespace.

        A fixed-field namespace is one that can have only specific fields. For example, the
        "model" namespace only allows commands like "modes" and "lambda". The field names are
        defined by the adapters' names.

        Parameters
        ----------
        namespace : str
            The namespace name. This is the first token in the instruction.

        adapter : :class:`.InstructionAdapter`
            The instruction adapter.

        overwrite : bool, optional
            Overwrite adapter with the same name, if present. Defaults to False.
        """
        assert namespace is not None

        for name in adapter.names:
            if name in self.fixed_field_adapters[namespace]:
                if overwrite:
                    LOGGER.info(
                        f"Overwriting existing {namespace} field '{name}' with {adapter}"
                    )
                else:
                    raise ValueError(
                        f"Field '{name}' in namespace {namespace} already exists. If you intend to "
                        f"overwrite the existing definition, set overwrite=True."
                    )

            self.fixed_field_adapters[namespace][name] = adapter

    def register_element(self, names, type_, **kwargs):
        """Add support for a model element such as a component or detector.

        Parameters
        ----------
        names : str or sequence
            The element name(s). Additional names define aliases. The first is considered the full
            name and is dumped in full archival mode. The last is considered the short form name and
            used in default dump mode. Any others are only used for parsing.

        type_ : type
            The element type. This should inherit from :class:`.ModelElement`.

        Other Parameters
        ----------------
        priority : int or str, optional
            The priority with which to parse this element. Lower numbers denote higher priority,
            with the number representing the index in :attr:`.KatScript.variable_field_adapters`.
            The priority can alternatively be specified as "highest" or "lowest", which makes the
            insertion index 0 (start) or -1 (end), respectively. Defaults to "lowest".

        overwrite : bool, optional
            Overwrite element with the same name, if present. Defaults to False.
        """
        return self.register_variable_field_adapter(
            ElementAdapter(names, ptype=type_), **kwargs
        )

    def _register_builtin_function(self, name, func, overwrite=False):
        """Register a built-in function.

        Built-in functions already have :class:`.Operation` wrappers.

        Parameters
        ----------
        name : str
            The function name.

        func : callable
            The callable to use when the function is called.

        overwrite : bool, optional
            Overwrite function with the same name, if present. Defaults to False.
        """
        if name in self.functions:
            if overwrite:
                LOGGER.info(f"Overwriting existing function '{name}'")
            else:
                raise ValueError(
                    f"Function '{name}' already exists. If you intend to overwrite the existing "
                    f"definition, set overwrite=True."
                )

        # Store the lambda function and the actual callable.
        self.functions[name] = func

    def register_function(self, name, func, **kwargs):
        """Add support for a function.

        Parameters
        ----------
        name : str
            The function name. This is the first token in the instruction.

        func : callable
            The function. This is called with the parsed expression arguments when the function is
            specified in kat script.

        Other Parameters
        ----------------
        overwrite : bool, optional
            Overwrite function with the same name, if present. Defaults to False.
        """
        self._register_builtin_function(
            name, lambda *args: Operation(name, func, *args), **kwargs
        )

    def register_action(self, names, type_, **kwargs):
        """Add support for an action.

        Parameters
        ----------
        names : str or sequence
            The element name(s). Additional names define aliases. The first is considered the full
            name and is dumped in full archival mode. The last is considered the short form name and
            used in default dump mode. Any others are only used for parsing.

        type_ : type
            The action type. This is instantiated with the parsed parameters when the action is
            specified in kat script.

        Other Parameters
        ----------------
        overwrite : bool, optional
            Overwrite action with the same name, if present. Defaults to False.
        """
        self.register_fixed_field_adapter(
            "analysis", AnalysisAdapter(names, ptype=type_), **kwargs
        )

    @property
    def namespaces(self):
        # Variable fields have to come before fixed fields.
        return list(self.variable_field_adapters) + list(self.fixed_field_adapters)

    @property
    def actions(self):
        return {
            field: adapter.ptype
            for field, adapter in self.fixed_field_adapters["analysis"].items()
        }

    def namespace_priority(self, namespace):
        """Determine the numerical priority of the specified namespace.

        Used for parsing kat script in the correct order.
        """
        try:
            return self._variable_field_namespace_priority[namespace]
        except KeyError:
            # Namespace not a variable field namespace. Assume it's a fixed field namespace, and
            # parse last.
            return float("inf")

    def namespace_fields(self, namespace):
        try:
            return self.fixed_field_adapters[namespace]
        except KeyError:
            return self.variable_field_adapters[namespace]

    def is_fixed_field_adapter(self, adapter):
        for namespace in self.fixed_field_adapters:
            if adapter.full_name in self.fixed_field_adapters[namespace]:
                return True
        return False

    def variable_field_adapter_by_ptype(self, ptype):
        """Get an adapter for a variable-field namespace by type."""
        for adapter in self.variable_field_adapters.values():
            if adapter.ptype == ptype:
                return adapter

    def fixed_field_adapter_by_ptype(self, namespace, ptype):
        """Get an adapter for a fixed-field namespace by type and namespace."""
        for adapter in self.fixed_field_adapters[namespace].values():
            if adapter.ptype == ptype:
                return adapter

    def resolve_namespace(self, field):
        """Determine the namespace for a given field.

        This will attempt to match only namespaces for which there are an explicit list of supported
        fields, or for which there is explicit matching behaviour. If no match can be found,
        None is returned.

        Parameters
        ----------
        field : str
            The field to determine the namespace for.

        Returns
        -------
        str
            The namespace corresponding to the specified field.

        Raises
        ------
        NamespaceNotFoundError
            If the namespace could not be determined.
        FieldAmbiguousError
            If the field is ambiguous, i.e. it resolves to more than one namespace.
        """
        # Search fixed fields.
        found_namespaces = []
        for namespace, fields in self.fixed_field_adapters.items():
            if field in fields:
                found_namespaces.append(namespace)

        if found_namespaces:
            if len(found_namespaces) > 1:
                raise FieldAmbiguousError(field, found_namespaces)

            # We found a single namespace.
            return found_namespaces[0]

        raise NamespaceNotFoundError(
            f"Namespace for field '{field}' could not be determined."
        )

    def namespace_field_adapter(self, namespace, field=None):
        """Get the instruction spec for the specified namespace and field."""
        assert namespace is not None

        # NOTE: self.fixed_field_adapters is a defaultdict, so trying to access the inner dict
        # will create the outer key; this __contains__ check is therefore needed.
        if namespace in self.fixed_field_adapters:
            try:
                return self.fixed_field_adapters[namespace][field]
            except KeyError:
                # Not a fixed field.
                pass

        if namespace in self.variable_field_adapters:
            return self.variable_field_adapters[namespace]

        if field is not None:
            thing = f"namespace '{namespace}' and field '{field}'"
        else:
            thing = f"namespace '{namespace}'"

        raise ValueError(f"Adapter with {thing} does not exist")

    def match_fuzzy_namespace(self, search, limit=3, cutoff=0.5):
        """Gets the namespace adapters that most closely match the specified string.

        Parameters
        ----------
        search : str
            The namespace to search for.

        limit : int, optional
            The maximum number of matches to return.

        cutoff : float, optional
            The cutoff below which to assume no match. This is the ratio as defined in the `Python
            documentation
            <https://docs.python.org/3/library/difflib.html#difflib.SequenceMatcher.ratio>`__.

        Returns
        -------
        list
            Up to `limit` closest matches.
        """
        return get_close_matches(search, self.namespaces, n=limit, cutoff=cutoff)
