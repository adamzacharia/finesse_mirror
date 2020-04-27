"""Kat script specification.

This module defines the kat script productions and the adapters to convert between kat script and
model objects/fields.

Specifications are used to build the parser at import time, so later changes to specification
objects here will have no effect on supported parsing syntax.
"""

import abc
import numpy as np
from .. import Model, components, detectors, gaussian, locks


class ProdSpec(metaclass=abc.ABCMeta):
    """Production specification defining a kat script instruction and how it maps to a type.

    Parameters
    ----------
    instruction : str
        The kat script instruction.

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
    """

    def __init__(self, instruction, getter, setter, doctype):
        self.instruction = str(instruction)
        self._getter = getter
        self._setter = setter
        self.doctype = doctype

    @abc.abstractmethod
    def execute(self, *args, **kwargs):
        """Execute the instruction."""
        raise NotImplementedError


class FieldProdSpec(ProdSpec):
    """Production specification for commands.

    Commands always set properties of a :class:`.Model` so this automatically builds an appropriate
    `getter` function to pass to :class:`.ProdSpec`.

    Parameters
    ----------
    instruction : str
        The kat script instruction.

    setter : callable
        The "setter" for the equivalent Python type. This is called by the parser to create or set
        the Python equivalent to the kat script instruction. No particular call signature is
        enforced and should be determined by the situation in which this object is used.

    doctype : type
        The type to use for script generation and documentation. This type's signature will be used
        to determine which parameters from `getter` to dump when generating kat script for this
        instruction. It will also be used to build the documentation for the kat script instruction.
    """

    def __init__(self, instruction, setter=None, doctype=None):
        if setter is None:
            setter = lambda model, field, value: setattr(model, field, value)

        super().__init__(
            instruction,
            getter=lambda model: model,  # Model is the object that contains the command property.
            setter=setter,
            doctype=doctype,
        )

    def execute(self, model, field, *args, **kwargs):
        """Set the model property.

        Parameters
        ----------
        model : :class:`.Model`
            The model for which to set the command property.

        field : str
            The model property to set.

        Other Parameters
        ----------------
        args, kwargs
            Anything else supported by the command setter.
        """
        return self._setter(model, field, args, kwargs)


class ElementProdSpec(ProdSpec):
    """Production specification for elements.

    Elements always get from and set to a :class:`.Model`, so this automatically builds appropriate
    `getter` and `setter` functions to pass to :class:`.ProdSpec`.

    Parameters
    ----------
    instruction : str
        The kat script instruction.

    ptype : type
        The Python component class this instruction builds. This is used to construct the element
        during creation, and as the source for the supported parameters for the parser and the
        docstring for the documentation.
    """

    def __init__(self, instruction, ptype):
        super().__init__(
            instruction,
            getter=lambda model, name: getattr(model, name),
            setter=lambda model, *args, **kwargs: model.add(ptype(*args, **kwargs)),
            doctype=ptype,
        )

    def execute(self, model, name, *args, **kwargs):
        """Create component and add to model.

        Parameters
        ----------
        model : :class:`.Model`
            The model to add to.

        name : str
            The component name.

        Other Parameters
        ----------------
        args, kwargs
            Anything else supported by the component type's constructor.
        """
        return self._setter(model, name, *args, **kwargs)


def _set_model_lambda0(model, _field, args, _kwargs):
    """Wrapper around :meth:`.Model.lambda0` and :meth:`.Model.epsilon`."""
    model.lambda0 = args
    model.epsilon = args / (2 * np.pi)


def _set_model_modes(model, _, args, kwargs):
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

    print("Args before", args, kwargs)

    args = list(args)
    # The first argument can be a list of modes, which we have to properly format.
    args[0] = format_mode_list(args[0])

    print("Args after", args, kwargs)

    model.select_modes(*args, **kwargs)


def populate_maps(cls):
    """Create convenience maps with the productions defined in `cls`."""

    parser_map = {}

    # Split aliases into separate productions.
    for namespaces, fields in cls._PRODUCTIONS.items():
        for namespace in namespaces:
            assert namespace not in parser_map, "Duplicate namespace."
            parser_map[namespace] = fields

    cls.PARSER_MAP = parser_map

    return cls


@populate_maps
class KatSpec:
    """Kat script specification.

    This defines the available instructions for the parser, and mappings to convert them to and from
    Python models.
    """

    # Constants used in component/command instructions.
    # Note: order by length descending!
    CONSTANTS = {"even", "odd", "lin", "log", "am", "pm"}

    # Mappings of kat script namespaces to adapter objects.
    # The adapters define rules to convert in both directions between kat script and the Finesse
    # model. The keys of this dict define the namespaces of the lexer.
    # When a value is a dict, its keys define explicitly the supported FIELD tokens. When it is a
    # list or string, FIELDs can be any supported ID (e.g. mylaser1).
    # Each of the keys here usually corresponds to a distinct Python type.
    # The order of the keys in this dict determines the parsing order. Earlier keys are parsed
    # first.
    _PRODUCTIONS = {
        # Higher priority components.
        ("beam_splitter", "bs"): ElementProdSpec(
            "beam_splitter", ptype=components.Beamsplitter,
        ),
        ("directional_beam_splitter", "dbs"): ElementProdSpec(
            "directional_beam_splitter", ptype=components.DirectionalBeamsplitter,
        ),
        ("isolator", "isol"): ElementProdSpec("isolator", ptype=components.Isolator,),
        ("laser", "l"): ElementProdSpec("laser", ptype=components.Laser,),
        ("lens",): ElementProdSpec("lens", ptype=components.Lens),
        ("mirror", "m"): ElementProdSpec("mirror", ptype=components.Mirror,),
        ("modulator", "mod"): ElementProdSpec("modulator", ptype=components.Modulator,),
        ("photodiode",): ElementProdSpec("photodiode", ptype=components.Photodiode),
        ("signal_generator", "fsig"): ElementProdSpec(
            "signal_generator", ptype=components.SignalGenerator,
        ),
        ("variable", "var"): ElementProdSpec("variable", ptype=components.Variable,),
        # Lower priority components.
        ("cavity", "cav"): ElementProdSpec("cavity", ptype=components.Cavity,),
        ("space", "s"): ElementProdSpec("space", ptype=components.Space),
        # Detectors.
        ("amplitude_detector", "ad"): ElementProdSpec(
            "amplitude_detector", ptype=detectors.AmplitudeDetector,
        ),
        ("beam_property_detector", "bp"): ElementProdSpec(
            "beam_property_detector", ptype=detectors.BeamPropertyDetector,
        ),
        ("ccd",): ElementProdSpec("ccd", ptype=detectors.CCD),
        ("ccdline",): ElementProdSpec("ccdline", ptype=detectors.CCDScanLine),
        ("ccdpx",): ElementProdSpec("ccdpx", ptype=detectors.CCDPixel),
        ("cp",): ElementProdSpec("cp", ptype=detectors.CavityPropertyDetector),
        ("fcam",): ElementProdSpec("fcam", ptype=detectors.FieldCamera),
        ("fline",): ElementProdSpec("fline", ptype=detectors.FieldScanLine),
        ("fpx",): ElementProdSpec("fpx", ptype=detectors.FieldPixel),
        ("motion_detector", "xd"): ElementProdSpec(
            "motion_detector", ptype=detectors.MotionDetector,
        ),
        ("power_detector", "pd"): ElementProdSpec(
            "power_detector", ptype=detectors.PowerDetector,
        ),
        ("quantum_noise_detector", "qd"): ElementProdSpec(
            "quantum_noise_detector", ptype=None,  # Not implemented yet.
        ),
        ("quantum_shot_noise_detector",): ElementProdSpec(
            "quantum_shot_noise_detector", ptype=None,  # Not implemented yet.
        ),
        ("splitpd",): ElementProdSpec("splitpd", ptype=detectors.SplitPD),
        # Lock.
        ("lock",): ElementProdSpec("lock", ptype=locks.Lock),
        # Gauss.
        ("gauss",): ElementProdSpec("gauss", ptype=gaussian.Gauss),
        # Model.
        ("model",): {
            "lambda": FieldProdSpec(
                "lambda", setter=_set_model_lambda0, doctype=Model.lambda0,
            ),
            "maxtem": FieldProdSpec("maxtem", doctype=Model.maxtem,),
            "modes": FieldProdSpec(
                "modes", setter=_set_model_modes, doctype=Model.homs
            ),
            "startnode": FieldProdSpec("startnode", doctype=Model.startnode,),
            "analysis": FieldProdSpec("analysis", doctype=None),
        },
    }

    # ANALYSES = {
    #     # Group actions.
    #     "parallel": ActionProdSpec("parallel", ptype=actions.Parallel),
    #     "serial": ActionProdSpec("serial", ptype=actions.Serial),
    #     # Axes.
    #     "noxaxis": ActionProdSpec("noxaxis", ptype=actions.Noxaxis),
    #     "xaxis": ActionProdSpec("xaxis", ptype=actions.Xaxis),
    #     "x2axis": ActionProdSpec("x2axis", ptype=actions.X2axis),
    #     "x3axis": ActionProdSpec("x3axis", ptype=actions.X3axis),
    #     # Model physics.
    #     "abcd": ActionProdSpec("abcd", ptype=actions.ABCD),
    #     "beam_trace": ActionProdSpec("beam_trace", ptype=actions.BeamTrace),
    #     "utility_trace": ActionProdSpec("utility_trace", ptype=actions.UtilityTrace),
    #     # Utilities.
    #     "debug": ActionProdSpec("debug", ptype=actions.Debug),
    #     "folder": ActionProdSpec("folder", ptype=actions.Folder),
    #     "incrementing_folder": ActionProdSpec(
    #         "incrementing_folder", ptype=actions.IncrementingFolder
    #     ),
    #     "plot": ActionProdSpec("plot", ptype=actions.Plot),
    #     "print": ActionProdSpec("print", ptype=actions.Printer),
    #     "print_model": ActionProdSpec("print_model", ptype=actions.PrintModel),
    #     "print_solution": ActionProdSpec("print_solution", ptype=actions.PrintSolution),
    #     "print_attr": ActionProdSpec("print_attr", ptype=actions.PrintAttr),
    #     "repr_attr": ActionProdSpec("repr_attr", ptype=actions.ReprAttr),
    # },
