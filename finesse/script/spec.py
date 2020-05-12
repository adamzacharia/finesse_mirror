"""Kat script specification.

This module defines the kat script productions and the adapters to convert between kat script and
model objects/fields.

Specifications are used to build the parser at import time, so later changes to specification
objects here will have no effect on supported parsing syntax.
"""

import abc
from inspect import signature
from difflib import get_close_matches
import logging
import numpy as np
from finesse import Model, components, detectors, gaussian, locks, element
from finesse.analysis import actions
from finesse.utilities.misc import Singleton
from ..frequency import Fsig

LOGGER = logging.getLogger(__name__)


class ProdSpec(metaclass=abc.ABCMeta):
    """Production specification defining a kat script instruction and how it maps to a type.

    Parameters
    ----------
    canonical_name : str
        The name to refer to this production in error messages. This is not necessarily the same as
        the kat script instruction.

    getter : callable
        The "getter" for the object that owns the Python representation of the production's
        parameters. For a spec representing a component this would be the equivalent component
        object, but for a command like maxtem this would be the model.

    setter : callable
        The "setter" for the equivalent Python type. This is called by the parser to create or set
        the Python equivalent to the kat script instruction. No particular call signature is
        enforced and should be determined by the situation in which this object is used.

    doctype : type
        The type to use for script generation and documentation. This type's signature will be used
        to determine which parameters from `getter` to dump when generating kat script for this
        instruction. It will also be used to build the documentation for the kat script instruction.

    doctype_excluded_args : sequence, optional
        The arguments the doctype takes that are not exposed to the user via kat script. This is
        used by :class:`.KatParserError` to report the available arguments for the setter if they
        e.g. mistype a command.
    """

    def __init__(
        self, canonical_name, getter, setter, doctype, doctype_excluded_args=None
    ):
        if doctype_excluded_args is None:
            doctype_excluded_args = []

        self.canonical_name = str(canonical_name)
        self._getter = getter
        self._setter = setter
        self.doctype = doctype
        self.doctype_excluded_args = doctype_excluded_args

    def execute(self, model, field, *args, **kwargs):
        """Execute the instruction in the model.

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
        return self._setter(model, field, *args, **kwargs)

    def _doc_sig_params(self):
        return signature(self.doctype).parameters

    @property
    def doc_parameters(self):
        """An ordered mapping of the doctype's parameter names to corresponding Parameter objects.

        See Python's :meth:`inspect.signature.parameters` for more information.
        """
        params = dict(self._doc_sig_params())

        # Include "self" in the excluded arguments.
        excluded = set(self.doctype_excluded_args)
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


class FieldProdSpec(ProdSpec):
    """Production specification for commands.

    Commands always set properties of a :class:`.Model` so this automatically builds an appropriate
    `getter` argument to pass to :class:`.ProdSpec`.

    Parameters
    ----------
    canonical_name : str
        The name to refer to this production in error messages. This is not necessarily the same as
        the kat script instruction.

    setter : callable, optional
        The "setter" for the equivalent Python type. This is called by the parser to create or set
        the Python equivalent to the kat script instruction. No particular call signature is
        enforced and should be determined by the situation in which this object is used.

    Other Parameters
    ----------------
    doctype : type, optional
        The type to use for script generation and documentation. This type's signature will be used
        to determine which parameters from `getter` to dump when generating kat script for this
        instruction. It will also be used to build the documentation for the kat script instruction.

    doctype_excluded_args : sequence, optional
        The arguments the doctype takes that are not exposed to the user via kat script. This is
        used by :class:`.KatParserError` to report the available arguments for the setter if they
        e.g. mistype a command.
    """

    def __init__(self, canonical_name, setter=None, **kwargs):
        if setter is None:
            setter = lambda model, field, value: setattr(model, field, value)

        super().__init__(
            canonical_name,
            getter=lambda model: model,  # Model is the object that contains the command property.
            setter=setter,
            **kwargs,
        )


class AnalysisProdSpec(FieldProdSpec):
    """Production specification for analyses.

    Analyses set the :attr:`Model.analysis` so this automatically builds appropriate `getter` and
    `setter` arguments to pass to :class:`.ProdSpec`.

    Parameters
    ----------
    canonical_name : str
        The name to refer to this production in error messages. This is not necessarily the same as
        the kat script instruction.

    Other Parameters
    ----------------
    doctype : type
        The type to use for script generation and documentation. This type's signature will be used
        to determine which parameters from `getter` to dump when generating kat script for this
        instruction. It will also be used to build the documentation for the kat script instruction.

    doctype_excluded_args : sequence, optional
        The arguments the doctype takes that are not exposed to the user via kat script. This is
        used by :class:`.KatParserError` to report the available arguments for the setter if they
        e.g. mistype a command.
    """

    def __init__(self, canonical_name, ptype):
        super().__init__(
            canonical_name, setter=self._set_analysis, doctype=ptype.__init__
        )
        self.ptype = ptype

    @classmethod
    def _set_analysis(cls, model, field, *args, **kwargs):
        """Create an action and set it as the analysis of the specified model.

        The field in this call is the analysis name.
        """
        root_action = cls._recursively_build_action(field, *args, **kwargs)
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


class ElementProdSpec(ProdSpec):
    """Production specification for elements.

    Elements always get from and set to a :class:`.Model`, so this automatically builds appropriate
    `getter` and `setter` arguments to pass to :class:`.ProdSpec`.

    Parameters
    ----------
    canonical_name : str
        The name to refer to this production in error messages. This is not necessarily the same as
        the kat script instruction.

    ptype : type
        The Python component class this instruction builds. This is used to construct the element
        during creation, and as the source for the supported parameters for the parser and the
        docstring for the documentation.
    """

    def __init__(self, canonical_name, ptype):
        super().__init__(
            canonical_name,
            getter=lambda model, name: getattr(model, name),
            setter=lambda model, name, *args, **kwargs: model.add(
                ptype(name, *args, **kwargs)
            ),
            doctype=ptype.__init__,
            doctype_excluded_args=["name"],
        )


def _set_model_fsig(model, field, f):
    model.fsig.f = f


def _set_model_lambda0(model, field, lambda0):
    """Wrapper around :meth:`.Model.lambda0` and :meth:`.Model.epsilon`."""
    model.lambda0 = lambda0
    model.epsilon = lambda0 / (2 * np.pi)


def _set_model_modes(model, _, *args, **kwargs):
    """Wrapper around :meth:`.Model.select_modes`"""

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
            "parallel": AnalysisProdSpec("parallel", ptype=actions.Parallel),
            "serial": AnalysisProdSpec("serial", ptype=actions.Serial),
            # Axes.
            "noxaxis": AnalysisProdSpec("noxaxis", ptype=actions.Noxaxis),
            "xaxis": AnalysisProdSpec("xaxis", ptype=actions.Xaxis),
            "x2axis": AnalysisProdSpec("x2axis", ptype=actions.X2axis),
            "x3axis": AnalysisProdSpec("x3axis", ptype=actions.X3axis),
            # Model physics.
            "abcd": AnalysisProdSpec("abcd", ptype=actions.ABCD),
            "beam_trace": AnalysisProdSpec("beam_trace", ptype=actions.BeamTrace),
            "utility_trace": AnalysisProdSpec(
                "utility_trace", ptype=actions.UtilityTrace
            ),
            # Utilities.
            "run_locks": AnalysisProdSpec("run_locks", ptype=actions.RunLocks),
            "debug": AnalysisProdSpec("debug", ptype=actions.Debug),
            "folder": AnalysisProdSpec("folder", ptype=actions.Folder),
            "plot": AnalysisProdSpec("plot", ptype=actions.Plot),
            "print": AnalysisProdSpec("print", ptype=actions.Printer),
            "print_model": AnalysisProdSpec("print_model", ptype=actions.PrintModel),
            "print_solution": AnalysisProdSpec(
                "print_solution", ptype=actions.PrintSolution
            ),
            "print_attr": AnalysisProdSpec("print_attr", ptype=actions.PrintAttr),
            "repr_attr": AnalysisProdSpec("repr_attr", ptype=actions.ReprAttr),
        },
        # Model.
        "model": {
            "lambda": FieldProdSpec(
                "lambda", setter=_set_model_lambda0, doctype=Model.lambda0.fset,
            ),
            "fsig": FieldProdSpec("fsig", setter=_set_model_fsig, doctype=Fsig,),
            "maxtem": FieldProdSpec("maxtem", doctype=Model.maxtem.fset),
            "modes": FieldProdSpec(
                "modes", setter=_set_model_modes, doctype=Model.homs.fset
            ),
            "startnode": FieldProdSpec("startnode", doctype=Model.startnode.fset),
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

        # Generate the default instruction namespace => field map, splitting aliases into separate
        # productions.
        for namespaces, fields in self._DEFAULT_INSTRUCTIONS.items():
            if isinstance(namespaces, str):
                namespaces = [namespaces]

            for namespace in namespaces:
                self.register_namespace(namespace, fields)

        for function, func in self._DEFAULT_FUNCTIONS.items():
            self.register_function(function, func)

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
