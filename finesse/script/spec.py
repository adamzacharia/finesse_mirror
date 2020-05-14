"""Kat script specification.

This module defines the kat script productions and the adapters to convert between kat script and
model objects/fields.

Specifications are used to build the parser at import time, so later changes to specification
objects here will have no effect on supported parsing syntax.
"""

import abc
from string import Template
from inspect import Parameter as SigParameter, signature
from difflib import get_close_matches
from collections.abc import Iterable
import logging
import numpy as np
from finesse import Model, components, detectors, gaussian, locks, element
from finesse.analysis import actions
from finesse.element import Parameter, ParameterRef, Constant, Operation
from finesse.utilities.misc import Singleton
from ..frequency import Fsig

LOGGER = logging.getLogger(__name__)


class ProdSpec(metaclass=abc.ABCMeta):
    """Production specification defining a kat script instruction and how it maps to a type.

    This encapsulates the required information to take a kat script instruction and generate a
    corresponding Python object (e.g. a :class:`.Laser` from a `laser l1 ...` instruction) and to
    dump that Python object back to kat script.

    This is an abstract class that should be subclassed. Concrete child classes should implement the
    `apply` and `_script_template_params` methods and may choose to also override other methods
    such as `_should_dump` or `_katify_value`.

    Parameters
    ----------
    name : str
        The name to refer to this production in error messages.

    templates : sequence
        Sequence of :py:class:`string.Template` containing supported syntax for this production.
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

            include
                A mapping of parameter names to :py:class:`inspect.Parameter` objects to include in
                addition to those in `doctype`.

            exclude
                A list of parameter names to exclude from those found in `doctype`. Note that
                `self` is by default excluded from the list of parameter values.
    """

    def __init__(self, name, templates, docspec):
        self.name = str(name)
        self.templates = templates

        # Ensure default keys are present.
        self.docspec = {**{"include": {}, "exclude": []}, **docspec}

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
            The object container from which to get parameters. For commands such as `maxtem` this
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
    def doctype_extra_args(self):
        """Extra parameters to include in addition to those found in the Python object's signature.

        Returns
        -------
        sequence
            Sequence of :py:class:`inspect.Parameter` objects to include.
        """
        return self.docspec["include"]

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

        # Include the extra arguments.
        params.update(self.doctype_extra_args)

        # Add `self` to the list of excluded arguments.
        excluded = set(self.docspec["exclude"])
        excluded.add("self")

        # Remove the excluded args.
        for key in excluded:
            params.pop(key)

        return params

    @property
    def doc_nargs(self):
        return len(self.doc_parameters)

    @property
    def doc_extra_nargs(self):
        return len(self.doctype_excluded_args)

    def param_values(self, container, include_empty=False):
        """A mapping of parameters to their values as supported by the Python object.

        Where a `container` supports variadic arguments, i.e. `*args` and `**kwargs`, it must
        implement corresponding `args` and `kwargs` attributes.

        Where a parameter value is either `None` or a :class:`~finesse.element.Parameter` with
        value `None` and the parameter's default value is also `None`, the parameter is not
        included in the mapping unless `include_empty` is set to `True`.

        Parameters
        ----------
        container : :py:class:`object`
            The Python object that contains this production's parameters.

        include_empty : bool, optional
            Return all parameters, including those which are set to their default value `None`;
            defaults to False.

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

            value_is_none = value is None or (
                hasattr(value, "value") and value.value is None
            )

            if not include_empty and (value_is_none and param.default is None):
                # This value is its default. Skip this parameter.
                LOGGER.debug(
                    f"Skipping parameter {arg} of {self.name} since its value in {container!r} is "
                    f"None, which is the default, and 'include_empty' is False"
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

    def script(self, container, namespace=True):
        """Given the supplied container, return the canonical kat script lines that represent this \
        command.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands, this is a
            :class:`.Model`, and for elements this can be e.g. :class:`.Laser`.

        namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Returns
        -------
        list
            The script lines.
        """
        # Use first template.
        try:
            return next(self.script_variations(container, namespace))
        except StopIteration:
            # No script corresponds to the current values.
            return

    def script_variations(self, container, namespace=True):
        """The available kat script variations for this instruction.

        Parameters
        ----------
        container
            The object container from which to get parameters. For commands, this is a
            :class:`.Model`, and for elements this can be e.g. :class:`.Laser`.

        namespace : bool, optional
            Add the namespace to the instruction; defaults to True.

        Yields
        ------
        list
            The script lines for the next variation.

        Returns
        -------
        None
            If the instruction is not to be dumped.
        """
        # The raw (un-dereferenced) parameter values.
        param_values = self.param_values(container)

        if not self._should_dump(param_values):
            LOGGER.debug(f"Skipping dump of {self.name}")
            return

        yield from [
            self._script_from_template(
                template, container, param_values=param_values, namespace=namespace
            )
            for template in self.templates
        ]

    def _script_from_template(self, template, container, **kwargs):
        """Generate kat script representing this instruction from the specified template."""
        script = template.substitute(self._script_template_params(container, **kwargs))

        # Remove trailing space from instructions with no arguments.
        return [line.strip() for line in script.splitlines()]

    @abc.abstractmethod
    def _script_template_params(self, container, param_values, namespace):
        """The substitution mapping for script templates."""
        raise NotImplementedError

    def _build_script_param_mapping(self, param_values):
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

        Returns
        -------
        dict
            The mapping from `pos_args` and `key_args` to their respective string arguments.
        """
        positional_args = []
        keyword_args = []

        doc_parameters = self.doc_parameters

        for keyword, raw_value in param_values.items():
            parameter = doc_parameters[keyword]

            if parameter.kind == SigParameter.VAR_POSITIONAL:
                # This is the *args variable argument.
                values = [self._katify_value(var_value) for var_value in raw_value]

                positional_args.extend(values)
                keyword_args.extend(values)
            elif parameter.kind == SigParameter.VAR_KEYWORD:
                # This is the **kwargs variable argument.
                key_values = [
                    f"{var_key}={self._katify_value(var_value)}"
                    for var_key, var_value in raw_value.items()
                ]

                positional_args.extend(key_values)
                keyword_args.extend(key_values)
            else:
                # Dereference any parameter/port/node/etc. references.
                value = self._katify_value(raw_value)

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
            "key_args": " ".join(keyword_args),
        }

    def _katify_value(self, value):
        """Get the kat script for the specified value."""
        return KatSpec().katify_value(value)


class CommandProdSpec(ProdSpec):
    """Production specification for commands.

    Commands always set properties of a :class:`.Model`.

    It is sometimes necessary to map script arguments to differently named Python object attributes,
    for which the `remapping` parameter can be used.

    Parameters
    ----------
    name : str
        The name to refer to this production in error messages.

    remapping : dict, optional
        A mapping from kat script parameters to the attributes used by :meth:`.CommandProdSpec.get`.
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

    def __init__(self, name, remapping=None, templates=None, **kwargs):
        if templates is None:
            templates = (
                Template("$namespace $field $pos_args"),
                Template("$namespace $field $key_args"),
                Template("$namespace $field ($pos_args)"),
                Template("$namespace $field ($key_args)"),
            )

        super().__init__(
            name, templates=templates, **kwargs,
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

    def _script_template_params(self, _, param_values, namespace):
        """The substitution mapping for script templates."""
        return {
            "namespace": "model" if namespace else "",
            "field": self.name,
            **self._build_script_param_mapping(param_values),
        }


class FsigCommandProdSpec(CommandProdSpec):
    """Production spec for the "fsig" command."""

    def __init__(self):
        super().__init__(
            "fsig",
            remapping={"value": "f"},
            docspec={"doctype": Fsig.__init__, "exclude": ["name"]},
        )

    def get(self, container, parameter):
        return super().get(getattr(container, "fsig"), parameter)

    def apply(self, model, _, value):
        setattr(getattr(model, "fsig"), "f", value)

    def _should_dump(self, param_values):
        # Don't create script when fsig is not set.
        return getattr(param_values["value"], "value") is not None


class LambdaCommandProdSpec(CommandProdSpec):
    """Production spec for the "lambda" command."""

    def __init__(self):
        super().__init__(
            "lambda",
            remapping={"value": "lambda0"},
            docspec={"doctype": Model.lambda0.fset},
        )

    def apply(self, model, _, value):
        setattr(model, "lambda0", value)
        setattr(model, "epsilon", value / (2 * np.pi))


class MaxTemCommandProdSpec(CommandProdSpec):
    """Production spec for the "maxtem" command."""

    def __init__(self):
        super().__init__(
            "maxtem",
            remapping={"value": "maxtem"},
            docspec={"doctype": Model.maxtem.fset},
        )

    def param_values(self, container):
        params = super().param_values(container)

        # Override the Python default of None to the kat script default of "off".
        if params["value"] is None:
            params["value"] = "off"

        return params


class ModesCommandProdSpec(CommandProdSpec):
    """Specific production spec for the "modes" command."""

    def __init__(self):
        super().__init__(
            "modes", remapping={"value": "homs"}, docspec={"doctype": Model.homs.fset},
        )

    def apply(self, model, _, *args, **kwargs):
        def format_mode_list(modes, level=1, maxdepth=2):
            """Recursively format a mode list up to maxdepth levels."""
            if isinstance(modes, list):
                if level > maxdepth:
                    raise ValueError(
                        f"Cannot specify mode list with greater than {maxdepth:d} dimensions."
                    )

                for i, mode in enumerate(modes):
                    modes[i] = format_mode_list(mode, level + 1)

            return modes

        args = list(args)
        # The first argument can be a list of modes, which we have to properly format.
        args[0] = format_mode_list(args[0])

        model.select_modes(*args, **kwargs)


class StartNodeCommandProdSpec(CommandProdSpec):
    """Specific production spec for the "startnode" command."""

    def __init__(self):
        super().__init__(
            "startnode",
            remapping={"node": "startnode"},
            docspec={"doctype": Model.startnode.fset},
        )

    def _should_dump(self, param_values):
        # Don't create script when the start node is not set.
        return param_values["node"] is not None


class AnalysisProdSpec(CommandProdSpec):
    """Production specification for analyses.

    Parameters
    ----------
    name : str
        The name to refer to this production in error messages.

    ptype : type
        The Python analysis class this instruction builds. This is used to construct the analysis
        during parsing, and as the source for the supported parameters for the generator.
    """

    def __init__(self, name, ptype, **kwargs):
        super().__init__(
            name,
            templates=(
                Template("$namespace $field ($pos_args)"),
                Template("$namespace $field ($key_args)"),
            ),
            docspec={"doctype": ptype.__init__},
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

        return action_type(*args, **kwargs)

    def _script_template_params(self, _, param_values, namespace):
        """The substitution mapping for script templates."""
        return {
            "namespace": "analysis" if namespace else "",
            "field": self.name,
            **self._build_script_param_mapping(param_values),
        }

    def _katify_value(self, value):
        """Get the kat script for the specified value."""
        if isinstance(value, Parameter):
            # Parameters are dumped by name in analyses.
            return value.full_name

        return super()._katify_value(value)


class ElementProdSpec(ProdSpec):
    """Production specification for elements.

    Elements always get from and set to a :class:`.Model`.

    Parameters
    ----------
    name : str
        The name to refer to this production in error messages.

    ptype : type
        The Python component class this instruction builds. This is used to construct the element
        during parsing, and as the source for the supported parameters for the generator.
    """

    def __init__(self, name, ptype):
        super().__init__(
            name,
            templates=(
                Template("$namespace $field $key_args"),
                Template("$namespace $field $pos_args"),
                Template("$namespace $field ($key_args)"),
                Template("$namespace $field ($pos_args)"),
            ),
            docspec={"doctype": ptype.__init__, "exclude": ["name"]},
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

    def _script_template_params(self, container, param_values, namespace):
        """The substitution mapping for script templates."""
        return {
            "namespace": self.name if namespace else "",
            "field": container.name,
            **self._build_script_param_mapping(param_values),
        }


class KatSpec(metaclass=Singleton):
    """Kat script specification.

    This defines the available instructions for the parser, and mappings to convert them to and from
    Python models. The default instructions, actions and keywords are built into public properties
    which may later be modified by users (e.g. to add support for custom commands). As such, these
    internal fields (beginning `_DEFAULT_`) should not be modified after import.

    The instance of this class is a singleton. Advanced users may wish to modify the instance to add
    support for custom components, functions and actions.

    Note: The correct behaviour of this class in the case of registration of custom components,
    functions and actions requires that it is instantiated when *needed* and not e.g. stored in
    the module at import time.
    """

    # Mappings of kat script namespaces and fields to adapter objects.
    #
    # The adapters define rules to convert in both directions between kat script instructions and
    # the Finesse model.
    #
    # The keys of this dict are tuples and define all of the namespaces that map to the same
    # instruction specification. Using more than one value here defines aliases.
    #
    # The values are either directly the production specification objects or dicts containing
    # production specifications as values. When the namespace key tuple's corresponding value is a
    # dict, that dict's keys define explicitly the namespace's supported FIELD tokens. When it is a
    # list or string, FIELDs can be any supported ID (e.g. mylaser1). Each of the keys here usually
    # corresponds to a distinct Python type. The order of the keys in this dict determines the
    # parsing order. Earlier keys are parsed first.
    _DEFAULT_INSTRUCTIONS = {
        # Higher priority components.
        ("beam_splitter", "bs"): ElementProdSpec(
            "beam_splitter", ptype=components.Beamsplitter,
        ),
        ("directional_beam_splitter", "dbs"): ElementProdSpec(
            "directional_beam_splitter", ptype=components.DirectionalBeamsplitter,
        ),
        ("isolator", "isol"): ElementProdSpec("isolator", ptype=components.Isolator,),
        ("laser", "l"): ElementProdSpec("laser", ptype=components.Laser,),
        "lens": ElementProdSpec("lens", ptype=components.Lens),
        ("mirror", "m"): ElementProdSpec("mirror", ptype=components.Mirror,),
        ("modulator", "mod"): ElementProdSpec("modulator", ptype=components.Modulator,),
        "photodiode": ElementProdSpec("photodiode", ptype=components.Photodiode),
        ("signal_generator", "sgen"): ElementProdSpec(
            "signal_generator", ptype=components.SignalGenerator,
        ),
        ("variable", "var"): ElementProdSpec("variable", ptype=components.Variable,),
        # Lower priority components.
        ("space", "s"): ElementProdSpec("space", ptype=components.Space),
        ("cavity", "cav"): ElementProdSpec("cavity", ptype=components.Cavity,),
        # Detectors.
        ("amplitude_detector", "ad"): ElementProdSpec(
            "amplitude_detector", ptype=detectors.AmplitudeDetector,
        ),
        ("beam_property_detector", "bp"): ElementProdSpec(
            "beam_property_detector", ptype=detectors.BeamPropertyDetector,
        ),
        "ccd": ElementProdSpec("ccd", ptype=detectors.CCD),
        "ccdline": ElementProdSpec("ccdline", ptype=detectors.CCDScanLine),
        "ccdpx": ElementProdSpec("ccdpx", ptype=detectors.CCDPixel),
        "cp": ElementProdSpec("cp", ptype=detectors.CavityPropertyDetector),
        "fcam": ElementProdSpec("fcam", ptype=detectors.FieldCamera),
        "fline": ElementProdSpec("fline", ptype=detectors.FieldScanLine),
        "fpx": ElementProdSpec("fpx", ptype=detectors.FieldPixel),
        ("motion_detector", "xd"): ElementProdSpec(
            "motion_detector", ptype=detectors.MotionDetector,
        ),
        ("power_detector_dc", "pd"): ElementProdSpec(
            "pd", ptype=detectors.PowerDetector,
        ),
        ("power_detector_demod_1", "pd1"): ElementProdSpec(
            "pd1", ptype=detectors.PowerDetectorDemod1,
        ),
        ("power_detector_demod_2", "pd2"): ElementProdSpec(
            "pd2", ptype=detectors.PowerDetectorDemod2,
        ),
        ("quantum_noise_detector", "qd"): ElementProdSpec(
            "quantum_noise_detector", ptype=None,  # Not implemented yet.
        ),
        ("quantum_shot_noise_detector",): ElementProdSpec(
            "quantum_shot_noise_detector", ptype=None,  # Not implemented yet.
        ),
        "splitpd": ElementProdSpec("splitpd", ptype=detectors.SplitPD),
        # Lock.
        "lock": ElementProdSpec("lock", ptype=locks.Lock),
        # Gauss.
        "gauss": ElementProdSpec("gauss", ptype=gaussian.Gauss),
        # Analyses.
        "analysis": {
            # Group actions.
            "parallel": AnalysisProdSpec(
                "parallel",
                ptype=actions.Parallel,
                docspec={"doctype": actions.Parallel.__init__},
            ),
            "serial": AnalysisProdSpec(
                "serial",
                ptype=actions.Serial,
                docspec={"doctype": actions.Serial.__init__},
            ),
            # Axes.
            "noxaxis": AnalysisProdSpec(
                "noxaxis",
                ptype=actions.Noxaxis,
                docspec={"doctype": actions.Noxaxis.__init__},
            ),
            "xaxis": AnalysisProdSpec(
                "xaxis",
                ptype=actions.Xaxis,
                docspec={"doctype": actions.Xaxis.__init__},
            ),
            "x2axis": AnalysisProdSpec(
                "x2axis",
                ptype=actions.X2axis,
                docspec={"doctype": actions.X2axis.__init__},
            ),
            "x3axis": AnalysisProdSpec(
                "x3axis",
                ptype=actions.X3axis,
                docspec={"doctype": actions.X3axis.__init__},
            ),
            # Model physics.
            "abcd": AnalysisProdSpec(
                "abcd", ptype=actions.ABCD, docspec={"doctype": actions.ABCD.__init__}
            ),
            "beam_trace": AnalysisProdSpec(
                "beam_trace",
                ptype=actions.BeamTrace,
                docspec={"doctype": actions.BeamTrace.__init__},
            ),
            "utility_trace": AnalysisProdSpec(
                "utility_trace",
                ptype=actions.UtilityTrace,
                docspec={"doctype": actions.UtilityTrace.__init__},
            ),
            # Utilities.
            "debug": AnalysisProdSpec(
                "debug",
                ptype=actions.Debug,
                docspec={"doctype": actions.Debug.__init__},
            ),
            "plot": AnalysisProdSpec(
                "plot", ptype=actions.Plot, docspec={"doctype": actions.Plot.__init__}
            ),
            "print": AnalysisProdSpec(
                "print",
                ptype=actions.Printer,
                docspec={"doctype": actions.Printer.__init__},
            ),
            "print_model": AnalysisProdSpec(
                "print_model",
                ptype=actions.PrintModel,
                docspec={"doctype": actions.PrintModel.__init__},
            ),
            "print_solution": AnalysisProdSpec(
                "print_solution",
                ptype=actions.PrintSolution,
                docspec={"doctype": actions.PrintSolution.__init__},
            ),
            "print_attr": AnalysisProdSpec(
                "print_attr",
                ptype=actions.PrintAttr,
                docspec={"doctype": actions.PrintAttr.__init__},
            ),
            "repr_attr": AnalysisProdSpec(
                "repr_attr",
                ptype=actions.ReprAttr,
                docspec={"doctype": actions.ReprAttr.__init__},
            ),
            "run_locks": AnalysisProdSpec(
                "run_locks",
                ptype=actions.RunLocks,
                docspec={"doctype": actions.RunLocks.__init__},
            ),
        },
        # Model.
        "model": {
            "fsig": FsigCommandProdSpec(),
            "lambda": LambdaCommandProdSpec(),
            "maxtem": MaxTemCommandProdSpec(),
            "modes": ModesCommandProdSpec(),
            "startnode": StartNodeCommandProdSpec(),
        },
    }

    # Parameter keywords.
    _DEFAULT_KEYWORDS = {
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

    # Available Finesse symbolics.
    _DEFAULT_OPERATORS = element.OPERATORS
    _DEFAULT_FUNCTIONS = element.FUNCTIONS
    _DEFAULT_CONSTANTS = element.CONSTANTS

    def __init__(self):
        # User-modifiable specifications.
        self.namespaces = {}
        self.functions = {}

        # Read only specifications.
        self.keywords = self._DEFAULT_KEYWORDS
        self.operators = self._DEFAULT_OPERATORS
        self.constants = self._DEFAULT_CONSTANTS
        self.operator_operations = element.OPERATOR_OPERATIONS
        self.function_operations = element.FUNCTION_OPERATIONS

        # Generate the default instruction namespace => field map, splitting aliases into separate
        # productions.
        for namespaces, fields in self._DEFAULT_INSTRUCTIONS.items():
            if isinstance(namespaces, str):
                namespaces = [namespaces]

            for namespace in namespaces:
                self.register_namespace(namespace, fields)

        for function, func in self._DEFAULT_FUNCTIONS.items():
            self.register_function(function, func)

    def katify_value(self, value):
        """Convert Finesse value to string, dereferencing any model objects.

        This converts sequences to kat lists, and dereferences any references to other kat objects
        like components, ports or nodes.
        """

        def constant_name(search):
            """Look up a :class:`.element.Constant` name by its instance."""
            # Check for a constant directly supported by the parser.
            for name, constant in self.constants.items():
                if search == constant:
                    return name
            # Otherwise return the constant's own representation.
            return str(search)

        def function_name(search):
            """Look up an :class:`.element.Operation` name by its instance."""
            # Check for a operations directly supported by the parser.
            for name, (function, _) in self.function_operations.items():
                if search == function:
                    return name
            # Otherwise return the function's own representation.
            return str(search)

        def operator_name(search):
            """Look up an operator name by its instance."""
            # Check for a operations directly supported by the parser.
            for name, function in self.operator_operations.items():
                if search == function:
                    return name
            # Otherwise return the operator's own representation.
            return str(search)

        if isinstance(value, str):
            if value not in self.keywords:
                value = f'"{value}"'
        elif isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, Parameter):
            value = self.katify_value(value.value)
        elif isinstance(value, ParameterRef):
            value = f"&{value.name}"
        elif isinstance(value, (components.Port, components.Node)):
            value = value.full_name
        elif isinstance(value, Constant):
            # Convert constant to kat script equivalent.
            value = constant_name(value)
        elif isinstance(value, Operation):
            # This is an Operation.
            sargs = (self.katify_value(arg) for arg in value.args)

            if value.op in self.operator_operations.values():
                # This is an operation in the form x*y.
                value = f"{operator_name(value.op)}".join(sargs)
            else:
                # This is a function in the form func(...).
                sarglist = ", ".join(sargs)
                value = f"{function_name(value.op)}({sarglist})"
        elif isinstance(value, actions.Action):
            spec = self.fixed_field_spec_by_ptype("analysis", value.__class__)
            value = " ".join(spec.script(value, namespace=False))
        elif isinstance(value, Iterable):
            # Call recursively until we get a string. This will stringify lists, numpy arrays, etc.
            piecelist = ", ".join(self.katify_value(piece) for piece in value)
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

        fields : dict or :class:`.ProdSpec`
            Dict containing supported instruction specification objects mapped by field, or a single
            instruction specification object. If a dict is specified, only the dict's keys are
            supported as field tokens by the instruction. If a single object is specified, then any
            valid field token is supported (e.g. component names).
        """
        if name in self.namespaces:
            raise ValueError(f"Namespace '{name}' already exists")

        # Build dict for analysis.
        if isinstance(fields, dict):
            # Ensure a copy is made of the fields, in case they were modified by another instance.
            fields = dict(fields)
        elif fields is None:
            fields = {}

        self.namespaces[name] = fields

    def register_element(self, name, type_):
        """Add support for a model element such as a component or detector.

        Parameters
        ----------
        name : str
            The element name. This is the first token in the instruction.

        type_ : type
            The element type. This should inherit from :class:`.ModelElement`.
        """
        return self.register_namespace(name, ElementProdSpec(name, ptype=type_))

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
        self.functions[name] = func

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
        self.namespaces["analysis"][name] = AnalysisProdSpec(name, ptype=type_)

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
        """Gets the namespace production specifications that most closely match the specified string.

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
