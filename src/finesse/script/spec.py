"""Kat script specification.

This module defines the kat script instructions and their adapters to convert to and from model
objects/fields.
"""

import abc
from enum import Flag, auto
from string import Template
from inspect import Parameter as SigParameter, signature, isclass
from difflib import get_close_matches
from collections.abc import Iterable
import logging
import numpy as np
from .exceptions import InconsistentDirectiveNamingError
from .. import Model, components, detectors, locks, symbols
from ..components import mechanical, electronics
from ..components.ligo import suspensions as ligo
from ..analysis import actions
from ..analysis import noise
from ..parameter import Parameter, ParameterRef
from ..utilities.misc import Singleton
from ..frequency import Fsig

LOGGER = logging.getLogger(__name__)


class ParsedStatement:
    """Container for parsed statements.

    Statements are top level instructions, e.g. commands, elements or the analysis tree.

    Parameters
    ----------
    directive : str
        The directive, e.g. "laser", "lambda", etc.

    args : tuple
        Any positional arguments defined in the script line.

    kwargs : dict
        Any keyword arguments defined in the script line.

    lineno : int
        The line number.

    name : str, optional
        The name specified for the directive (e.g. "m1") if appropriate for the instruction type;
        defaults to None.
    """

    def __init__(self, directive, args, kwargs, lineno, name=None):
        self.directive = directive
        self.args = args
        self.kwargs = kwargs
        self.lineno = lineno
        self.name = name

        if self.adapter.named and name is None:
            raise InconsistentDirectiveNamingError(directive, required=True)
        elif not self.adapter.named and name is not None:
            raise InconsistentDirectiveNamingError(directive, required=False)

    @property
    def node_name(self):
        """Unique name to use as the AST node."""
        if not self.adapter.named:
            if not self.adapter.singular:
                # This is a command that can be specified multiple times, but has no name (e.g. `link`).
                # This means we can't use the name as a unique node name. Append the line number
                # instead.
                return f"{self.name}_{self.lineno}"

            return self.directive

        return self.name

    @property
    def user_instruction(self):
        """The full instruction as specified by the user in the script.

        This is used in error messages when referring to what the user wrote.

        Note: whitespace is normalised.

        Examples
        --------
        ``laser l1`` returns ``laser l1``

        ``lambda`` returns ``lambda``

        ``model lambda`` returns ``model lambda``
        """
        pieces = [self.directive]

        if self.adapter.named:
            pieces.append(self.name)

        return " ".join([piece for piece in pieces])

    @property
    def user_directive(self):
        """The first/both part(s) of user's instruction depending on adapter type.

        This is used in error messages when an error occurs with an instruction (e.g. with its
        parameters).

        Note: whitespace is normalised.

        Examples
        --------
        ``laser l1`` returns ``laser``

        ``lambda`` returns ``lambda``

        ``model lambda`` returns ``model lambda``
        """
        if not self.adapter.named:
            return self.user_instruction

        return self.directive

    @property
    def adapter(self):
        return KatSpec().directives[self.directive]

    @property
    def build_last(self):
        return self.adapter.build_last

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

    def __str__(self):
        fields = dict(
            directive=self.directive,
            args=self.args,
            kwargs=self.kwargs,
            lineno=self.lineno,
        )

        if self.adapter.named:
            fields["name"] = self.name

        kwargs = [f"{key}={value}" for key, value in fields.items()]

        return f"{self.__class__.__name__}({', '.join(kwargs)})"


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
    """Adapter defining a kat script instruction and how it maps to/from a type.

    This encapsulates the required information to take a kat script instruction and generate a
    corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...` instruction) and to
    dump that Python object back to kat script.

    This is an abstract class that should be subclassed. Concrete child classes should implement the
    `apply` and `_script_template_substitutions` methods and may choose to also override other
    methods such as `_is_dumpable_given_values` or `_katify_value`.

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

    named : bool
        Whether the instruction requires a name.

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

        Note: when a parameter has no explicit default value, the keyword-only argument `default`
        should be left out or set to :py:attr:`inspect.Parameter.empty`.

    can_parse : bool, optional
        Whether the instruction can be parsed from kat script; defaults to True.

    can_unparse : bool, optional
        Whether the corresponding Python object can be represented in kat script; defaults to True.

    build_last : bool, optional
        Whether to build the Python object last, regardless of dependencies. This is useful for
        elements with implicit dependencies (see e.g. the cavity adapter). Be careful using this
        flag because statements for other adapters that depend on statements for adapters with this
        flag will be built first. Defaults to False.

    Raises
    ------
    ValueError
        If `aliases` sequence has less than 1 entry.
    """

    # Supported syntax variations for this instruction. These are used to generate both kat script
    # and syntax for use in documentation.
    TEMPLATES = {
        # Optional arguments in positional form; single-line.
        TemplateSpec.STANDARD: Template("$preamble $pos_args"),
        # Optional arguments in positional form; multi-line.
        TemplateSpec.MULTILINE: Template("$preamble $pos_args_multi"),
        # Optional arguments in keyword form; single-line.
        TemplateSpec.KWARGS: Template("$preamble $key_args"),
        # Optional arguments in keyword form; multi-line.
        TemplateSpec.KWARGS
        | TemplateSpec.MULTILINE: Template("$preamble $key_args_multi"),
    }

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.KWARGS

    def __init__(
        self,
        aliases,
        ptype,
        singular,
        named,
        callspec,
        arg_proxy_map=None,
        can_parse=True,
        can_unparse=True,
        build_last=False,
    ):
        if isinstance(aliases, str):
            aliases = [aliases]

        if len(aliases) < 1:
            raise ValueError("At least one alias must be specified in 'aliases'")

        self.aliases = aliases
        self.ptype = ptype
        self.singular = singular
        self.named = named

        # Ensure default keys are present.
        self.callspec = {**{"exclude": []}, **callspec}

        self._arg_proxy_map = arg_proxy_map
        self.can_parse = can_parse
        self.can_unparse = can_unparse
        self.build_last = build_last

    @property
    def full_name(self):
        return self.aliases[0]

    @property
    def short_name(self):
        return self.aliases[-1]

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
        dict`
            A mapping of parameter names to :py:class:`inspect.Parameter` objects.
        """
        params = dict(signature(self.signature_type).parameters)

        # Remove the excluded args.
        for key in self.signature_type_excluded_args:
            del params[key]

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

        Where a parameter value is either `None` or a :class:`.Parameter` with value `None` and the
        parameter's default value is also `None`, the parameter is not included in the mapping
        unless `include_empty` is set to `True`.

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
        **kwargs
            Keyword parameters supported by :meth:`._script_template_substititions`.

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
        **kwargs
            Keyword parameters supported by :meth:`._syntax_template_substitutions`.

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
        self, container, param_values, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        raise NotImplementedError

    @abc.abstractmethod
    def _syntax_template_substitutions(self, full=False):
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

    Commands set properties of a :class:`.Model`.
    """

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.STANDARD

    def _script_template_substitutions(
        self, _, param_values, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "preamble": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, full=False):
        """The substitution mapping for syntax templates."""
        return {
            "preamble": self.full_name if full else self.short_name,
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
            singular=True,
            named=False,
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
            singular=True,
            named=False,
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
            "modes",
            Model.select_modes,
            singular=True,
            named=False,
            callspec={"exclude": ["self"]},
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
            singular=False,
            named=False,
            callspec={"exclude": ["self"]},
            can_unparse=False,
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


class IntrixCommandAdapter(CommandAdapter):
    """Adapter for the "intrix" command.

    Link commands may be specified multiple times.
    """

    def __init__(self):
        super().__init__(
            "intrix",
            None,
            singular=False,
            named=False,
            callspec={"exclude": ["self"]},
            can_unparse=False,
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
        DOF = statement.args[0]
        factors, readouts = statement.args[1::2], statement.args[2::2]
        if len(factors) != len(readouts):
            raise Exception("Must specify 'factor, readout' pairs")
        for factor, readout in zip(factors, readouts):
            model.input_matrix_dc[DOF, readout] = factor


class AnalysisAdapter(InstructionAdapter):
    """Adapter for analyses."""

    DEFAULT_TEMPLATE_SPEC = TemplateSpec.MULTILINE

    def __init__(self, name, ptype, **kwargs):
        super().__init__(
            name,
            ptype,
            singular=True,  # There can only be one top-level analysis.
            named=False,
            callspec={"exclude": ["self"]},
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
        root_action = self._recursively_build_action(statement)
        setattr(model, "analysis", root_action)

    @classmethod
    def _recursively_build_action(cls, statement):
        spec = KatSpec()

        action_type = spec.actions[statement.directive]

        # Ensure args and kwargs are mutable.
        args = list(statement.args)
        kwargs = dict(statement.kwargs)

        for index, arg in enumerate(args):
            if isinstance(arg, tuple) and arg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = arg
                args[index] = cls._recursively_build_action(
                    ParsedStatement(
                        nested_name, nested_args, nested_kwargs, statement.lineno
                    )
                )

        for key, kwarg in kwargs.items():
            if isinstance(kwarg, tuple) and kwarg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = kwarg
                kwargs[key] = cls._recursively_build_action(
                    ParsedStatement(
                        nested_name, nested_args, nested_kwargs, statement.lineno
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
        self, _, param_values, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "preamble": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, full=False):
        """The substitution mapping for syntax templates."""
        return {
            "preamble": self.full_name if full else self.short_name,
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
    """

    def __init__(self, *args, **kwargs):
        super().__init__(
            *args,
            singular=False,
            named=True,
            callspec={"exclude": ["self", "name"]},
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
        model.add(self.ptype(statement.name, *statement.args, **statement.kwargs))

    def _script_template_substitutions(
        self, container, param_values, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        name = self.full_name if full else self.short_name

        return {
            "preamble": f"{name} {container.name}",
            **self._build_script_param_mapping(param_values, full, indent_level),
        }

    def _syntax_template_substitutions(self, full=False):
        """The substitution mapping for syntax templates."""
        name = self.full_name if full else self.short_name

        return {
            "preamble": f"{name} name",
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
    unparsing during the lifetime of that Python kernel.

    Instructions can be "named" and "singular". Elements (e.g. "laser" or "pd") have names and are
    not singular, whereas most commands (e.g. "lambda") and actions (e.g. "xaxis") are singular
    and unnamed. The command "link" is neither singular nor named.

    The "build_last" flag tells the kat script builder to wait until other instructions are built
    before building it. This can be used in circumstances where implicit dependencies exist (e.g.
    with cavities) and should not be set unless necessary.
    """

    # List of default elements in (aliases, type, kwargs) form. :class:`.InstructionAdapter` objects
    # are created for each element and the aliases are each mapped to their corresponding adapter.
    # Order here does not matter.
    _DEFAULT_ELEMENTS = [
        # Components.
        (("amplifier", "amp"), electronics.Amplifier),
        (("beam_splitter", "bs"), components.Beamsplitter),
        # Cavity's `build_last` flag is set because it implicitly depends on any nodes that appear
        # in the path from its start port back to itself, so its dependencies cannot be determined
        # within the topological order of the AST.
        (("cavity", "cav"), components.Cavity, {"build_last": True}),
        (("degree_of_freedom", "dof"), components.DegreeOfFreedom),
        (("directional_beam_splitter", "dbs"), components.DirectionalBeamsplitter),
        (("filter_zpk", "zpk"), electronics.ZPKFilter),
        (("filter_butter", "butter"), electronics.ButterFilter),
        (("filter_cheby1", "cheby1"), electronics.Cheby1Filter),
        (("isolator", "isol"), components.Isolator),
        (("laser", "l"), components.Laser),
        ("lens", components.Lens),
        (("mirror", "m"), components.Mirror),
        (("modulator", "mod"), components.Modulator),
        ("readout", components.Readout),
        (("squeezer", "sq"), components.Squeezer),
        ("readout_dc", components.ReadoutDC),
        ("readout_rf", components.ReadoutRF),
        (("variable", "var"), components.Variable),
        # Detectors.
        (("amplitude_detector", "ad"), detectors.AmplitudeDetector),
        (("beam_property_detector", "bp"), detectors.BeamPropertyDetector),
        ("ccd", detectors.CCD),
        ("ccdline", detectors.CCDScanLine),
        ("ccdpx", detectors.CCDPixel),
        ("cp", detectors.CavityPropertyDetector),
        ("fcam", detectors.FieldCamera),
        ("fline", detectors.FieldScanLine),
        ("fpx", detectors.FieldPixel),
        ("gouy", detectors.Gouy),
        ("mmd", detectors.ModeMismatchDetector),
        (("motion_detector", "xd"), detectors.MotionDetector),
        (("power_detector_dc", "pd"), detectors.PowerDetector),
        (("power_detector_demod_1", "pd1"), detectors.PowerDetectorDemod1),
        (("power_detector_demod_2", "pd2"), detectors.PowerDetectorDemod2),
        (("quantum_noise_detector", "qnoised"), detectors.QuantumNoiseDetector),
        (
            ("quantum_noise_detector_demod_1", "qnoised1"),
            detectors.QuantumNoiseDetectorDemod1,
        ),
        (
            ("quantum_noise_detector_demod_2", "qnoised2"),
            detectors.QuantumNoiseDetectorDemod2,
        ),
        (("quantum_shot_noise_detector", "qshot"), detectors.QuantumShotNoiseDetector),
        (
            ("quantum_shot_noise_detector_demod_1", "qshot1"),
            detectors.QuantumShotNoiseDetectorDemod1,
        ),
        (
            ("quantum_shot_noise_detector_demod_2", "qshot2"),
            detectors.QuantumShotNoiseDetectorDemod2,
        ),
        (("signal_generator", "sgen"), components.SignalGenerator),
        ("splitpd", detectors.SplitPD),
        (("zpk_actuator", "actuator"), electronics.ZPKNodeActuator),
        # Connectors.
        (("space", "s"), components.Space),
        ("nothing", components.Nothing),
        # Mechanics.
        ("free_mass", mechanical.FreeMass),
        ("pendulum", mechanical.Pendulum),
        ("ligo_triple", ligo.LIGOTripleSuspension),
        # Lock.
        ("lock", locks.Lock),
        # Noises.
        ("noise", noise.ClassicalNoise),
        # Gauss.
        (
            "gauss",
            components.Gauss,
            # Use the :attr:`.Gauss._specified_params` attribute to dump the `kwargs` argument.
            {
                "arg_proxy_map": {
                    # Same as default signature.
                    "node": (("node", SigParameter.POSITIONAL_OR_KEYWORD), {}),
                    # Map kwargs argument to Gauss._specified_params.
                    "kwargs": (("_specified_params", SigParameter.VAR_KEYWORD), {}),
                },
            },
        ),
    ]

    # List of default command adapters.
    _DEFAULT_COMMAND_ADAPTERS = [
        FsigCommandAdapter(),
        LambdaCommandAdapter(),
        ModesCommandAdapter(),
        LinkCommandAdapter(),
        IntrixCommandAdapter(),
    ]

    # List of default action names and types.
    _DEFAULT_ACTIONS = [
        # Group actions.
        ("parallel", actions.Parallel),
        ("serial", actions.Serial),
        # Axes.
        ("noxaxis", actions.Noxaxis),
        ("xaxis", actions.Xaxis),
        ("x2axis", actions.X2axis),
        ("x3axis", actions.X3axis),
        # Model physics.
        ("noise_analysis", noise.NoiseAnalysis),
        ("abcd", actions.ABCD),
        ("beam_trace", actions.BeamTrace),
        # Utilities.
        ("debug", actions.Debug),
        ("plot", actions.Plot),
        ("print", actions.Printer),
        ("print_model", actions.PrintModel),
        ("print_solution", actions.PrintSolution),
        ("print_attr", actions.PrintAttr),
        ("repr_attr", actions.ReprAttr),
        ("run_locks", actions.RunLocks),
    ]

    _SUPPORTED_KEYWORDS = {
        # None.
        "none",
        # HOM collections.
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
        # Filter types.
        "lowpass",
        "highpass",
        "bandpass",
        "bandstop",
        # Beam properties (see :class:`finesse.detectors.compute.gaussian.BeamProperty`).
        "w",
        "w0",
        "z",
        "zr",
        "gouy",
        "div",
        "rc",
        "q",
        # Cavity properties (see :class:`finesse.detectors.compute.gaussian.CavityProperty`).
        "length",
        "l",
        "gouy",
        "loss",
        "finesse",
        "fsr",
        "fwhm",
        "pole",
        "modesep",
        "q",
        "g",
        "stability",
        "s",
        "resolution",
        "w",
        "w0",
        "z",
        "r",
        "tau",
    }

    _SUPPORTED_CONSTANTS = symbols.CONSTANTS

    _SUPPORTED_OPERATORS = {
        "+": symbols.OPERATORS["__add__"],
        "-": symbols.OPERATORS["__sub__"],
        "*": symbols.OPERATORS["__mul__"],
        "**": symbols.OPERATORS["__pow__"],
        "/": symbols.OPERATORS["__truediv__"],
        "//": symbols.OPERATORS["__floordiv__"],
    }

    # Built-in functions.
    _DEFAULT_FUNCTIONS = symbols.FUNCTIONS

    def __init__(self):
        # Modifiable specifications. These are dynamically supported by the parser.
        self.directives = {}
        self.functions = {}

        # Fixed specifications. These require explicit parser support.
        self.constants = self._SUPPORTED_CONSTANTS
        self.keywords = self._SUPPORTED_KEYWORDS
        self.operators = self._SUPPORTED_OPERATORS

        # Add support for the default instructions, analyses and functions.
        for elementdata in self._DEFAULT_ELEMENTS:
            self.register_element(*elementdata)
        for adapter in self._DEFAULT_COMMAND_ADAPTERS:
            self.register_adapter(adapter)
        for name, ptype in self._DEFAULT_ACTIONS:
            self.register_analysis(name, ptype)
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
            """Look up a :class:`.symbols.Constant` name by its instance."""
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
        elif isinstance(value, symbols.Constant):
            # Convert constant to kat script equivalent.
            value = constant_name(value)
        elif isinstance(value, symbols.Operation):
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
            adapter = self.adapter_by_type(value.__class__)
            value = adapter.script(value, full=full, indent_level=indent_level + 1)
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
        """All reserved strings.

        This is primarily useful for tests.
        """
        return list(self.keywords) + list(self.constants)

    def register_adapter(self, adapter, overwrite=False):
        """Add parser and generator support for the specified adapter.

        Parameters
        ----------
        adapter : :class:`.InstructionAdapter`
            The adapter.

        overwrite : bool, optional
            Overwrite adapter with the same name, if present. Defaults to False.
        """
        for alias in adapter.aliases:
            if alias in self.directives:
                if overwrite:
                    LOGGER.info(
                        f"Overwriting existing directive '{alias}' with {adapter}"
                    )
                else:
                    raise KeyError(
                        f"Directive '{alias}' from {adapter} already exists (provided by "
                        f"{self.directives[alias]}). If you intend to overwrite the existing "
                        f"definition, set overwrite=True."
                    )

            self.directives[alias] = adapter

    def register_element(self, aliases, ptype, element_kwargs=None, **kwargs):
        """Add support for a model element such as a component or detector.

        Parameters
        ----------
        aliases : str or sequence
            The instruction alias(es). The first is considered the full name and is dumped in full
            archival mode. The last is considered the short form name and used in default dump mode.
            Any other specified aliases are only supported for parsing.

        ptype : type
            The element type. This should inherit from :class:`.ModelElement`.

        element_kwargs : mapping, optional
            Keyword arguments to pass to the adapter constructor; defaults to None.

        Other Parameters
        ----------------
        **kwargs
            Keyword parameters supported by :meth:`register_adapter`.
        """
        if element_kwargs is None:
            element_kwargs = {}

        return self.register_adapter(
            ElementAdapter(aliases, ptype=ptype, **element_kwargs), **kwargs
        )

    def register_analysis(self, name, ptype, **kwargs):
        """Add support for an analysis.

        Parameters
        ----------
        name : str
            The analysis name.

        ptype : type
            The action type. This is instantiated with the parsed parameters when the action is
            specified in kat script.

        Other Parameters
        ----------------
        **kwargs
            Keyword parameters supported by :meth:`register_adapter`.
        """
        self.register_adapter(AnalysisAdapter(name, ptype), **kwargs)

    def _register_builtin_function(self, name, func, overwrite=False):
        """Register a built-in function.

        Built-in functions already have :class:`.symbols.Operation` wrappers.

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
        **kwargs
            Keyword parameters supported by :meth:`._register_builtin_function`.
        """
        self._register_builtin_function(
            name, lambda *args: symbols.Operation(name, func, *args), **kwargs
        )

    @property
    def actions(self):
        return {
            name: adapter.ptype
            for name, adapter in self.directives.items()
            if isinstance(adapter, AnalysisAdapter)
        }

    def adapter_by_type(self, ptype):
        """Get adapter given its Python type."""
        for adapter in self.directives.values():
            if adapter.ptype == ptype:
                return adapter

        raise ValueError(f"Could not find adapter for '{ptype!r}'")

    def match_fuzzy_directive(self, search, limit=3, cutoff=0.5):
        """Get the directives that most closely match the specified string.

        Parameters
        ----------
        search : str
            The directive to search for.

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
        return get_close_matches(search, self.directives, n=limit, cutoff=cutoff)
