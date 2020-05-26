"""Kat script specification.

This module defines the kat script instructions and their adapters to convert to and from model
objects/fields.
"""

import abc
from string import Template
from inspect import Parameter as SigParameter, signature
from difflib import get_close_matches
from collections.abc import Iterable
import logging
import numpy as np
from .. import Model, components, detectors, gaussian, locks, element
from ..components import mechanical
from ..components.ligo import suspensions as ligo
from ..analysis import actions
from ..element import Parameter, ParameterRef, Constant, Operation
from ..utilities.misc import Singleton
from ..frequency import Fsig
from ..exceptions import KatParserError

LOGGER = logging.getLogger(__name__)


def _value_is_none(value):
    """Check if the value is None, supporting Parameter objects."""
    return value is None or (hasattr(value, "value") and value.value is None)


class InstructionAdapter(metaclass=abc.ABCMeta):
    """Adapter defining a kat script instruction and how it maps to a type.

    This encapsulates the required information to take a kat script instruction and generate a
    corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...` instruction) and to
    dump that Python object back to kat script.

    This is an abstract class that should be subclassed. Concrete child classes should implement the
    `apply` and `_script_template_params` methods and may choose to also override other methods
    such as `_should_dump` or `_katify_value`.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    templates : sequence
        Sequence of :py:class:`string.Template` containing supported syntax for this instruction.
        These are used to generate both kat script and syntax form variations for use in
        documentation.

        Each template supports the following placeholders:

            $namespace
                The instruction's namespace, e.g. `model` or `laser`.

            $field
                The instruction's field, e.g. `lambda` or `l1`.

            $pos_args
                The list of arguments in positional form. This will dump arguments as positional
                arguments unless keyword-only, in which case they are still dumped as keyword
                arguments.

            $key_args
                The list of arguments in keyword form. This will dump arguments as positional
                arguments unless positional-only, in which case they are still dumped as positional
                arguments.

        The first template is considered the canonical template and will be used for generation of
        kat script by default.

    docspec : mapping
        Specification to define how parameters are dumped. This should be a mapping containing:

            doctype
                The callable to use to get the basic call signature. The signature of this callable
                is inspected in order to obtain the available parameters.

            exclude
                A list of parameter names to exclude from those found in `doctype`. Note that
                `self` is by default excluded from the list of parameter values.

    Raises
    ------
    ValueError
        If names sequence has less than 1 entry.
    """

    def __init__(self, names, templates, docspec):
        if isinstance(names, str):
            names = [names]

        if len(names) < 1:
            raise ValueError("At least one alias must be specified in 'names'")

        self.names = names
        self.templates = templates

        # Ensure default keys are present.
        self.docspec = {**{"exclude": []}, **docspec}

    @property
    def full_name(self):
        return self.names[0]

    @property
    def short_name(self):
        return self.names[-1]

    @abc.abstractmethod
    def apply(self, model, field, *args, **kwargs):
        """The "setter" for the equivalent Python type.

        This is called by the parser to create or set the Python equivalent to the kat script
        instruction. No particular call signature is enforced and should be determined by the
        situation in which this object is used.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        field : str
            The field name.

        Other Parameters
        ----------------
        args, kwargs
            Anything else supported by the setter.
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
    def doctype_excluded_args(self):
        """Arguments to exclude from those found in the Python object's signature.

        Returns
        -------
        sequence
            Sequence of strings representing the names of parameters to exclude.
        """
        return self.docspec["exclude"]

    @property
    def doc_parameters(self):
        """Ordered mapping of the Python object's supported parameters.

        The included and excluded arguments in `docspec` are added and removed from the parameters
        found from the Python object's signature, respectively.

        Returns
        -------
        dict
            A mapping of parameter names to :py:class:`inspect.Parameter` objects.
        """
        params = dict(signature(self.docspec["doctype"]).parameters)

        # Remove the excluded args.
        for key in self.doctype_excluded_args:
            params.pop(key)

        return params

    @property
    def doc_positional_args(self):
        """Ordered mapping of the Python object's supported positional parameters."""
        return {
            name: param
            for name, param in self.doc_parameters.items()
            if param.kind
            in (SigParameter.POSITIONAL_ONLY, SigParameter.POSITIONAL_OR_KEYWORD)
        }

    @property
    def doc_keyword_args(self):
        """Ordered mapping of the Python object's supported keyword parameters."""
        return {
            name: param
            for name, param in self.doc_parameters.items()
            if param.kind
            in (SigParameter.POSITIONAL_OR_KEYWORD, SigParameter.KEYWORD_ONLY)
        }

    @property
    def doc_nargs(self):
        """Number of positional arguments in the constructor."""
        return len(self.doc_positional_args)

    @property
    def doc_extra_nargs(self):
        return len(self.doctype_excluded_args)

    def _param_values(self, container, full=False):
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

        full : bool, optional
            Include values for all arguments, including values that are set to the default; defaults
            to False.

        Returns
        -------
        dict
            A mapping of parameter names to their corresponding values in `container`.

        Raises
        ------
        Exception
            When the signature of `container` contains a variadic argument `args` or `kwargs` but
            does not contain a corresponding `args` or `kwargs` attribute.
        """

        def parameters_equal(value_a, value_b):
            """Compare the real value of a value, including parameters."""
            if hasattr(value_a, "value"):
                value_a = value_a.value
            if hasattr(value_b, "value"):
                value_b = value_b.value

            try:
                return bool(value_a == value_b)
            except ValueError:
                try:
                    return all(value_a == value_b)
                except ValueError:
                    pass

            # Assume not equal.
            return False

        params = {}

        for arg, param in self.doc_parameters.items():
            try:
                value = self.get(container, arg)
            except AttributeError as e:
                if param.kind in (
                    SigParameter.VAR_POSITIONAL,
                    SigParameter.VAR_KEYWORD,
                ):
                    raise Exception(
                        f"The object {container!r} has variadic argument '{param.name}' but no "
                        f"corresponding attribute {container.__class__.__name__}.{param.name}. "
                        f"This attribute is required in order to allow generation of kat script "
                        "from the Python object."
                    ) from e
                else:
                    raise

            if not full and parameters_equal(value, param.default):
                # This value is its default. Skip this parameter.
                LOGGER.debug(
                    f"Skipping parameter {arg} of {self.full_name} since its value in "
                    f"{container!r} is set to its default, and 'full' is False"
                )
                continue

            params[arg] = value

        return params

    def _should_dump(self, param_values):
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

    def script(self, container, **kwargs):
        """Given the supplied container, return the canonical kat script lines that represent this \
        command.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands, this is a
            :class:`.Model`, and for elements this can be e.g. :class:`.Laser`.

        Other Parameters
        ----------------
        full : bool, optional
            Include values for all arguments, including values that are set to the default; defaults
            to False.

        indent_level : int, optional
            The indent level; defaults to 0. Used for nested analyses.

        namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Returns
        -------
        list
            The script lines.
        None
            If the container in its current state has no kat script representation.
        """
        # Use first template.
        try:
            return next(self.script_variations(container, **kwargs))
        except StopIteration:
            # No script corresponds to the current values.
            return

    def script_variations(self, container, full=False, **kwargs):
        """The available kat script variations for this instruction.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands, this is a
            :class:`.Model`, and for elements this can be e.g. :class:`.Laser`.

        full : bool, optional
            Include values for all arguments, including values that are set to the default; defaults
            to False.

        Other Parameters
        ----------------
        indent_level : int, optional
            The indent level; defaults to 0. Used for nested analyses.

        add_namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Yields
        ------
        list
            The script lines for the next variation.
        """
        # The raw (un-dereferenced) parameter values.
        param_values = self._param_values(container, full=full)

        if not self._should_dump(param_values):
            LOGGER.debug(f"Skipping dump of {self.full_name}")
            return

        yield from [
            self._script_from_template(
                template, container, param_values=param_values, full=full, **kwargs
            )
            for template in self.templates
        ]

    def _script_from_template(self, template, container, **kwargs):
        """Generate kat script representing this instruction from the specified template."""
        script = template.substitute(self._script_template_params(container, **kwargs))
        return script.strip()

    @abc.abstractmethod
    def _script_template_params(
        self, container, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        raise NotImplementedError

    def _build_script_param_mapping(self, param_values, full, indent_level):
        """Build script parameter substitution mapping.

        This inspects the doctype signature and returns two forms of the equivalent Python object's
        arguments. Positional-only arguments are always given as values, and keyword-only arguments
        are always given as key-values. The forms determine how the positional-or-keyword arguments
        are handled:

            pos_args
                Optional arguments as values.

            key_args
                Optional arguments as key-values.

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
            The mapping from `pos_args` and `key_args` to their respective string arguments.
        """

        def to_multi(args):
            """Convert arg list to multi-line arg string."""
            args = [arg.strip() for arg in args]
            indent = " " * 4
            outer_indent = indent * indent_level
            inner_indent = outer_indent + indent
            multi_args = f"\n{inner_indent}".join(args)
            return f"(\n{inner_indent}{multi_args}\n{outer_indent})"

        positional_args = []
        keyword_args = []

        doc_parameters = self.doc_parameters

        for keyword, raw_value in param_values.items():
            parameter = doc_parameters[keyword]

            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument.
                values = [
                    self._katify_value(var_value, full, indent_level)
                    for var_value in raw_value
                ]

                positional_args.extend(values)
                keyword_args.extend(values)
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument.
                key_values = [
                    f"{var_key}={self._katify_value(var_value, full, indent_level)}"
                    for var_key, var_value in raw_value.items()
                ]

                positional_args.extend(key_values)
                keyword_args.extend(key_values)
            else:
                # Dereference any parameter/port/node/etc. references.
                value = self._katify_value(raw_value, full, indent_level)

                key_value = f"{keyword}={value}"

                if parameter.kind == SigParameter.POSITIONAL_ONLY:
                    positional_args.append(value)
                    keyword_args.append(value)
                elif parameter.kind == SigParameter.KEYWORD_ONLY:
                    positional_args.append(key_value)
                    keyword_args.append(key_value)
                else:
                    positional_args.append(value)
                    keyword_args.append(key_value)

        return {
            "pos_args": " ".join(positional_args),
            "pos_args_multi": to_multi(positional_args),
            "key_args": " ".join(keyword_args),
            "key_args_multi": to_multi(keyword_args),
        }

    def _katify_value(self, value, full, indent_level):
        """Get the kat script for the specified value."""
        return KatSpec().katify_value(value, full=full, indent_level=indent_level)


class CommandAdapter(InstructionAdapter):
    """Adapter for commands.

    Commands always set properties of a :class:`.Model`.

    It is sometimes necessary to map script arguments to differently named Python object attributes,
    for which the `remapping` parameter can be used.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    remapping : dict, optional
        A mapping from kat script parameters to the attributes used by :meth:`.CommandAdapter.get`.
        If a key is not specified here, parameter and attribute names are assumed to be the same.

    Other Parameters
    ----------------
    docspec : mapping
        Specification to define how parameters are dumped. This should be a mapping containing:

            doctype
                The callable to use to get the basic call signature. The signature of this callable
                is inspected in order to obtain the available parameters.

            include
                A mapping of parameter names to :py:class:`inspect.Parameter` objects to include in
                addition to those in `doctype`.

            exclude
                A list of parameter names to exclude from those found in `doctype`. Note that
                `self` is by default excluded from the list of parameter values.
    """

    def __init__(self, names, remapping=None, templates=None, **kwargs):
        if templates is None:
            templates = (
                Template("$namespace $field $pos_args"),
                Template("$namespace $field $key_args"),
            )

        super().__init__(
            names, templates=templates, **kwargs,
        )

        if remapping is None:
            remapping = {}

        self.remapping = remapping

    def apply(self, model, field, value):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        field : str
            The field name.

        value
            The value to set.
        """
        setattr(model, field, value)

    def get(self, container, parameter):
        """The "getter" for the equivalent Python type.

        This is called by the generator to get the `parameter` value in the `container`. For
        instance, this gets the `P` attribute from a :class:`.Laser` instance during the dumping of
        a `laser` instruction.

        Parameters
        ----------
        container : :class:`.Model`
            The model.

        parameter : str
            The attribute of :class:`.Model` to get.

        Returns
        -------
        The requested field value.
        """
        # Get the remapped field, if appropriate.
        return super().get(container, self.remapping.get(parameter, parameter))

    def _script_template_params(
        self, _, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "namespace": "model" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
        }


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
            remapping={"value": "f"},
            docspec={"doctype": Fsig.__init__, "exclude": ["self", "name"]},
        )

    def get(self, container, parameter):
        return super().get(getattr(container, "fsig"), parameter)

    def apply(self, model, _, value):
        setattr(getattr(model, "fsig"), "f", value)

    def _should_dump(self, param_values):
        # Don't create script when fsig is not set.
        return getattr(param_values["value"], "value") is not None


class LambdaCommandAdapter(CommandAdapter):
    """Adapter for the "lambda" command."""

    def __init__(self):
        super().__init__(
            "lambda",
            remapping={"value": "lambda0"},
            docspec={"doctype": Model.lambda0.fset, "exclude": ["self"]},
        )

    def apply(self, model, _, value):
        setattr(model, "lambda0", value)
        setattr(model, "epsilon", value / (2 * np.pi))


class ModesCommandAdapter(CommandAdapter):
    """Adapter for the "modes" command."""

    def __init__(self):
        super().__init__(
            "modes",
            remapping={"value": "homs"},
            docspec={"doctype": Model.homs.fset, "exclude": ["self"]},
        )

    def apply(self, model, _, *args, **kwargs):
        model.select_modes(*args, **kwargs)


class StartNodeCommandAdapter(CommandAdapter):
    """Adapter for the "startnode" command."""

    def __init__(self):
        super().__init__(
            "startnode",
            remapping={"node": "startnode"},
            docspec={"doctype": Model.startnode.fset, "exclude": ["self"]},
        )

    def _should_dump(self, param_values):
        # Don't create script when the start node is not set.
        return param_values["node"] is not None


class AnalysisAdapter(CommandAdapter):
    """Adapter for analyses.

    Parameters
    ----------
    names : str or sequence
        The instruction name(s). Additional names define aliases. The first is considered the full
        name and is dumped in full archival mode. The last is considered the short form name and
        used in default dump mode. Any others are only used for parsing.

    ptype : type
        The Python analysis class this instruction builds. This is used to construct the analysis
        during parsing, and as the source for the supported parameters for the generator.
    """

    def __init__(self, names, ptype, **kwargs):
        super().__init__(
            names,
            templates=(
                Template("$namespace $field $pos_args_multi"),
                Template("$namespace $field $key_args_multi"),
            ),
            docspec={"doctype": ptype.__init__, "exclude": ["self"]},
        )

        self.ptype = ptype

    def apply(self, model, field, *args, **kwargs):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        field : str
            The field name.

        Other Parameters
        ----------------
        args, kwargs
            Anything else supported by the setter.
        """
        root_action = self._recursively_build_action(field, *args, **kwargs)
        setattr(model, "analysis", root_action)

    @classmethod
    def _recursively_build_action(cls, action_name, *args, **kwargs):
        spec = KatSpec()

        action_type = spec.actions[action_name]

        # Ensure args and kwargs are mutable.
        args = list(args)
        kwargs = dict(kwargs)

        for index, arg in enumerate(args):
            if isinstance(arg, tuple) and arg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = arg
                args[index] = cls._recursively_build_action(
                    nested_name, *nested_args, **nested_kwargs
                )

        for key, kwarg in kwargs.items():
            if isinstance(kwarg, tuple) and kwarg[0] in spec.actions:
                # Build nested action.
                nested_name, (nested_args, nested_kwargs) = kwarg
                kwargs[key] = cls._recursively_build_action(
                    nested_name, *nested_args, **nested_kwargs
                )

        try:
            action = action_type(*args, **kwargs)
        except TypeError as e:
            # The constructor call was invalid. Interpret the exception in the context of the action
            # spec.
            KatParserError.interpret_exception(
                e, spec.fixed_field_spec_by_ptype("analysis", action_type)
            )
            raise e

        return action

    def _script_template_params(
        self, _, param_values, add_namespace=True, full=False, indent_level=0
    ):
        """The substitution mapping for script templates."""
        return {
            "namespace": "analysis" if add_namespace else "",
            "field": self.full_name if full else self.short_name,
            **self._build_script_param_mapping(param_values, full, indent_level),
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
        The Python component class this instruction builds. This is used to construct the element
        during parsing, and as the source for the supported parameters for the generator.
    """

    def __init__(self, names, ptype):
        super().__init__(
            names,
            templates=(
                Template("$namespace $field $key_args"),
                Template("$namespace $field $pos_args"),
            ),
            docspec={"doctype": ptype.__init__, "exclude": ["self", "name"]},
        )

        self.ptype = ptype

    def apply(self, model, field, *args, **kwargs):
        """The "setter" for the equivalent Python type.

        Parameters
        ----------
        model : :class:`.Model`
            The model to use to execute this instruction.

        field : str
            The field name.

        Other Parameters
        ----------------
        args, kwargs
            Anything else supported by the setter.
        """
        model.add(self.ptype(field, *args, **kwargs))

    def _script_template_params(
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


class KatSpec(metaclass=Singleton):
    """Kat script specification.

    This defines the available instructions for the parser, and adapters that convert them to and
    from Python models. The default instructions, actions and keywords are built into public
    properties which may later be modified by users (e.g. to add support for custom commands). As
    such, these internal fields (beginning `_DEFAULT_`) should not be modified after import.

    The instance of this class is a singleton. Advanced users may wish to modify the instance to add
    support for custom components, functions and actions. These are then available for parsing and
    unparsing.
    """

    # Mappings of kat script namespaces and fields to adapters.
    #
    # The keys of this dict are strings defining the canonical namespace for the instruction. If the
    # instruction defines aliases, these are also added as namespaces pointing to the same adapter
    # by the constructor.
    #
    # The values are either directly the adapter objects or dicts containing adapters as values.
    # When the namespace key tuple's corresponding value is a dict, that dict's keys define
    # explicitly the namespace's supported FIELD tokens. When it is a list or string, FIELDs can be
    # any supported ID (e.g. mylaser1). Each of the keys here usually corresponds to a distinct
    # Python type. The order of the keys in this dict determines the parsing order. Earlier keys are
    # parsed first.
    _DEFAULT_INSTRUCTIONS = {
        # Higher priority components.
        "beam_splitter": ElementAdapter(
            ("beam_splitter", "bs"), ptype=components.Beamsplitter,
        ),
        "directional_beam_splitter": ElementAdapter(
            ("directional_beam_splitter", "dbs"),
            ptype=components.DirectionalBeamsplitter,
        ),
        "isolator": ElementAdapter(("isolator", "isol"), ptype=components.Isolator),
        "laser": ElementAdapter(("laser", "l"), ptype=components.Laser),
        "lens": ElementAdapter("lens", ptype=components.Lens),
        "mirror": ElementAdapter(("mirror", "m"), ptype=components.Mirror),
        "modulator": ElementAdapter(("modulator", "mod"), ptype=components.Modulator,),
        "photodiode": ElementAdapter("photodiode", ptype=components.Photodiode),
        "variable": ElementAdapter(("variable", "var"), ptype=components.Variable),
        # Lower priority components.
        "space": ElementAdapter(("space", "s"), ptype=components.Space),
        "cavity": ElementAdapter(("cavity", "cav"), ptype=components.Cavity,),
        # Detectors.
        "amplitude_detector": ElementAdapter(
            ("amplitude_detector", "ad"), ptype=detectors.AmplitudeDetector,
        ),
        "beam_property_detector": ElementAdapter(
            ("beam_property_detector", "bp"), ptype=detectors.BeamPropertyDetector,
        ),
        "ccd": ElementAdapter("ccd", ptype=detectors.CCD),
        "ccdline": ElementAdapter("ccdline", ptype=detectors.CCDScanLine),
        "ccdpx": ElementAdapter("ccdpx", ptype=detectors.CCDPixel),
        "cp": ElementAdapter("cp", ptype=detectors.CavityPropertyDetector),
        "fcam": ElementAdapter("fcam", ptype=detectors.FieldCamera),
        "fline": ElementAdapter("fline", ptype=detectors.FieldScanLine),
        "fpx": ElementAdapter("fpx", ptype=detectors.FieldPixel),
        "motion_detector": ElementAdapter(
            ("motion_detector", "xd"), ptype=detectors.MotionDetector,
        ),
        "power_detector_dc": ElementAdapter(
            ("power_detector_dc", "pd"), ptype=detectors.PowerDetector,
        ),
        "power_detector_demod_1": ElementAdapter(
            ("power_detector_demod_1", "pd1"), ptype=detectors.PowerDetectorDemod1,
        ),
        "power_detector_demod_2": ElementAdapter(
            ("power_detector_demod_2", "pd2"), ptype=detectors.PowerDetectorDemod2,
        ),
        "quantum_noise_detector": ElementAdapter(
            ("quantum_noise_detector", "qd"), ptype=None,  # Not implemented yet.
        ),
        "quantum_shot_noise_detector": ElementAdapter(
            "quantum_shot_noise_detector", ptype=None,  # Not implemented yet.
        ),
        "splitpd": ElementAdapter("splitpd", ptype=detectors.SplitPD),
        "free_mass": ElementAdapter("free_mass", ptype=mechanical.FreeMass),
        "ligo_triple": ElementAdapter("ligo_triple", ptype=ligo.LIGOTripleSuspension),
        "signal_generator": ElementAdapter(
            ("signal_generator", "sgen"), ptype=components.SignalGenerator,
        ),
        # Lock.
        "lock": ElementAdapter("lock", ptype=locks.Lock),
        # Gauss.
        "gauss": ElementAdapter("gauss", ptype=gaussian.Gauss),
        # Analyses.
        "analysis": {
            # Group actions.
            "parallel": AnalysisAdapter(
                "parallel",
                ptype=actions.Parallel,
                docspec={"doctype": actions.Parallel.__init__},
            ),
            "serial": AnalysisAdapter(
                "serial",
                ptype=actions.Serial,
                docspec={"doctype": actions.Serial.__init__},
            ),
            # Axes.
            "noxaxis": AnalysisAdapter(
                "noxaxis",
                ptype=actions.Noxaxis,
                docspec={"doctype": actions.Noxaxis.__init__},
            ),
            "xaxis": AnalysisAdapter(
                "xaxis",
                ptype=actions.Xaxis,
                docspec={"doctype": actions.Xaxis.__init__},
            ),
            "x2axis": AnalysisAdapter(
                "x2axis",
                ptype=actions.X2axis,
                docspec={"doctype": actions.X2axis.__init__},
            ),
            "x3axis": AnalysisAdapter(
                "x3axis",
                ptype=actions.X3axis,
                docspec={"doctype": actions.X3axis.__init__},
            ),
            # Model physics.
            "abcd": AnalysisAdapter(
                "abcd", ptype=actions.ABCD, docspec={"doctype": actions.ABCD.__init__}
            ),
            "beam_trace": AnalysisAdapter(
                "beam_trace",
                ptype=actions.BeamTrace,
                docspec={"doctype": actions.BeamTrace.__init__},
            ),
            "utility_trace": AnalysisAdapter(
                "utility_trace",
                ptype=actions.UtilityTrace,
                docspec={"doctype": actions.UtilityTrace.__init__},
            ),
            # Utilities.
            "debug": AnalysisAdapter(
                "debug",
                ptype=actions.Debug,
                docspec={"doctype": actions.Debug.__init__},
            ),
            "plot": AnalysisAdapter(
                "plot", ptype=actions.Plot, docspec={"doctype": actions.Plot.__init__}
            ),
            "print": AnalysisAdapter(
                "print",
                ptype=actions.Printer,
                docspec={"doctype": actions.Printer.__init__},
            ),
            "print_model": AnalysisAdapter(
                "print_model",
                ptype=actions.PrintModel,
                docspec={"doctype": actions.PrintModel.__init__},
            ),
            "print_solution": AnalysisAdapter(
                "print_solution",
                ptype=actions.PrintSolution,
                docspec={"doctype": actions.PrintSolution.__init__},
            ),
            "print_attr": AnalysisAdapter(
                "print_attr",
                ptype=actions.PrintAttr,
                docspec={"doctype": actions.PrintAttr.__init__},
            ),
            "repr_attr": AnalysisAdapter(
                "repr_attr",
                ptype=actions.ReprAttr,
                docspec={"doctype": actions.ReprAttr.__init__},
            ),
            "run_locks": AnalysisAdapter(
                "run_locks",
                ptype=actions.RunLocks,
                docspec={"doctype": actions.RunLocks.__init__},
            ),
        },
        # Model.
        "model": {
            "fsig": FsigCommandAdapter(),
            "lambda": LambdaCommandAdapter(),
            "modes": ModesCommandAdapter(),
            "startnode": StartNodeCommandAdapter(),
        },
    }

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
        # User-modifiable specifications.
        self.namespaces = {}
        self.functions = {}

        # Read only specifications.
        self.constants = self._SUPPORTED_CONSTANTS
        self.keywords = self._SUPPORTED_KEYWORDS
        self.operators = self._SUPPORTED_OPERATORS

        # Generate the default instruction namespace => field map, mapping aliases to the same
        # adapters.
        for namespace, fields in self._DEFAULT_INSTRUCTIONS.items():
            self.register_namespace(namespace, fields)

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
            spec = self.fixed_field_spec_by_ptype("analysis", value.__class__)
            value = spec.script(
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

    def register_namespace(self, name, fields):
        """Add support for a namespace.

        Parameters
        ----------
        name : str
            The namespace name. This is the first token in the instruction.

        fields : dict or :class:`.InstructionAdapter`
            Dict containing supported instruction adapters mapped by field, or a single instruction
            adapter. If a dict is specified, only the dict's keys are supported as field tokens by
            the instruction. If a single object is specified, then any valid field token is
            supported (e.g. component names).
        """
        names = set([name])

        if isinstance(fields, dict):
            # Ensure a copy is made of the fields, in case they were modified by another instance.
            fields = dict(fields)
        else:
            # Add the adapter's aliases as namespaces.
            names.update(fields.names)

        for name in names:
            if name in self.namespaces:
                raise ValueError(f"Namespace '{name}' already exists")

            self.namespaces[name] = fields

    def register_element(self, names, type_):
        """Add support for a model element such as a component or detector.

        Parameters
        ----------
        names : str or sequence
            The element name(s). Additional names define aliases. The first is considered the full
            name and is dumped in full archival mode. The last is considered the short form name and
            used in default dump mode. Any others are only used for parsing.

        type_ : type
            The element type. This should inherit from :class:`.ModelElement`.
        """
        namespace = names if isinstance(names, str) else names[0]

        return self.register_namespace(namespace, ElementAdapter(names, ptype=type_))

    def _register_builtin_function(self, name, func):
        """Register a built-in function.

        Built-in functions already have :class:`.Operation` wrappers.
        """
        if name in self.functions:
            raise ValueError(f"Function '{name}' already exists")

        # Store the lambda function and the actual callable.
        self.functions[name] = func

    def register_function(self, name, func):
        """Add support for a function.

        Parameters
        ----------
        name : str
            The function name. This is the first token in the instruction.

        func : callable
            The function. This is called with the parsed expression arguments when the function is
            specified in kat script.
        """
        if name in self.functions:
            raise ValueError(f"Function '{name}' already exists")

        self._register_builtin_function(
            name, lambda *args: Operation(name, func, *args)
        )

    def register_action(self, name, type_):
        """Add support for an action.

        Parameters
        ----------
        name : str
            The action name. This is the first token in the instruction.

        type_ : type
            The action type. This is instantiated with the parsed parameters when the action is
            specified in kat script.
        """
        if name in self.namespaces["analysis"]:
            raise ValueError(f"Action '{name}' already exists")

        # Add action spec.
        self.namespaces["analysis"][name] = AnalysisAdapter(name, ptype=type_)

    @property
    def actions(self):
        return {
            field: spec.ptype for field, spec in self.namespaces["analysis"].items()
        }

    def is_namespace(self, namespace):
        return namespace in self.namespaces

    def namespace_fields(self, namespace):
        return self.namespaces[namespace]

    @property
    def fixed_field_namespaces(self):
        """Namespaces with only a specific set of supported field values."""
        return {
            namespace: fields
            for namespace, fields in self.namespaces.items()
            if isinstance(fields, dict)
        }

    def is_fixed_field_namespace(self, namespace):
        """Check if namespace is a fixed field variety."""
        return namespace in self.fixed_field_namespaces

    @property
    def variable_field_namespaces(self):
        """Namespaces with any possible field value."""
        return {
            namespace: spec
            for namespace, spec in self.namespaces.items()
            if not isinstance(spec, dict)
        }

    def variable_field_spec_by_ptype(self, ptype):
        """Get a spec for a variable-field namespace by type."""
        for namespace, spec in self.variable_field_namespaces.items():
            if spec.ptype == ptype:
                return namespace, spec

    def fixed_field_spec_by_ptype(self, namespace, ptype):
        """Get a spec for a fixed-field namespace by type and namespace."""
        for spec in self.fixed_field_namespaces[namespace].values():
            if spec.ptype == ptype:
                return spec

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
        None
            If the namespace was not found.

        Raises
        ------
        ValueError
            If the field is ambiguous, i.e. it resolves to more than one namespace.
        """
        # Search fixed fields.
        found_namespaces = []
        for namespace, fields in self.fixed_field_namespaces.items():
            if field in fields:
                found_namespaces.append(namespace)

        if found_namespaces:
            if len(found_namespaces) > 1:
                namespace_list = ", ".join(found_namespaces)
                raise ValueError(
                    f"Cannot resolve ambiguous field '{field}' without an explicit namespace "
                    f"because it is provided by multiple namespaces ({namespace_list}). Please add "
                    f"the intended namespace before '{field}', e.g. "
                    f"'{found_namespaces[0]} {field}'."
                    f"{self.fixed_field_namespaces}"
                )

            # We found a single namespace.
            return found_namespaces[0]

    def namespace_field_spec(self, namespace, field):
        """Get the instruction spec for the specified namespace and field."""
        spec_fields = self.namespace_fields(namespace)

        if isinstance(spec_fields, dict):
            # Only specific FIELD values are supported by this namespace.
            spec = spec_fields[field]
        else:
            spec = spec_fields

        return spec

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
