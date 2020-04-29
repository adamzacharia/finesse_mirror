"""Kat script specification.

This module defines the kat script productions and the adapters to convert between kat script and
model objects/fields.
"""

from collections import namedtuple
from copy import deepcopy
import numpy as np
from .. import analysis, components, detectors, gaussian, locks


# Instructions parsed from kat script: the token type, name, argument list and line it starts on.
Instruction = namedtuple("Instruction", ["type", "name", "args", "line"])


class ProdSpec:
    """Production specification defining a kat script instruction and how it maps to a type."""

    def __init__(self, instruction, get, create, aliases=None, priority=0):
        if aliases is None:
            aliases = []

        self.instruction = str(instruction)
        self.get = get
        self.create = create
        self.aliases = tuple(aliases)
        self.priority = int(priority)


class ElementProdSpec(ProdSpec):
    def __init__(self, instruction, ptype, aliases=None, priority=0):
        super().__init__(
            instruction,
            get=lambda model, name: getattr(model, name),
            create=lambda model, *args, **kwargs: model.add(ptype(*args, **kwargs)),
            aliases=aliases,
            priority=priority,
        )

        self.ptype = ptype


class ActionProdSpec(ProdSpec):
    def __init__(self, instruction, ptype, aliases=None, priority=0):
        super().__init__(
            instruction,
            get=lambda model: model.analysis,
            create=None,  # Handled by main parser code.
            aliases=aliases,
            priority=priority,
        )

        self.ptype = ptype


def _set_model_fsig(model, value):
    """Wrapper around :meth:`.Model.lambda0` and :meth:`.Model.epsilon`."""
    model.fsig.f = value


def _set_model_lambda0(model, value):
    """Wrapper around :meth:`.Model.lambda0` and :meth:`.Model.epsilon`."""
    model.lambda0 = value
    model.epsilon = value / (2 * np.pi)


def _set_model_modes(model, *args, **kwargs):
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


def populate_maps(cls):
    """Create convenience maps with the productions defined in `cls`."""

    def _token_specs(token):
        specs = {}

        for spec in cls.PRODUCTIONS[token]:
            specs[spec.instruction] = spec

            for alias in spec.aliases:
                # Copy spec and remove aliases.
                alias_spec = deepcopy(spec)
                alias_spec.aliases = []
                specs[alias] = alias_spec

        return specs

    # Build production lists with aliases separated into their own fields.
    cls.COMMAND_SPECS = _token_specs("COMMAND")
    cls.COMPONENT_SPECS = _token_specs("COMPONENT")
    cls.ACTION_SPECS = _token_specs("ACTION")

    # Available instruction names, sorted in descending order of length (for matching in the parser).
    cls.COMMAND_NAMES = sorted(
        cls.COMMAND_SPECS, key=lambda cmd: len(cmd), reverse=True
    )
    cls.COMPONENT_NAMES = sorted(
        cls.COMPONENT_SPECS, key=lambda cmd: len(cmd), reverse=True
    )
    cls.ACTION_NAMES = sorted(cls.ACTION_SPECS, key=lambda cmd: len(cmd), reverse=True)

    # All available names.
    cls.ALL_NAMES = sorted(
        (*cls.COMMAND_NAMES, *cls.COMPONENT_NAMES, *cls.ACTION_NAMES),
        key=lambda cmd: len(cmd),
        reverse=True,
    )

    return cls


@populate_maps
class KatSpec:
    """Kat script specification.

    In theory this doesn't need to be an object, but due to SLY's slyness having this as an object
    avoids issues with variables in decorators (which SLY converts to tokens).
    """

    # Mappings of kat script instructions to Python types.
    # These define adapters to convert between kat script and the Finesse model.
    # The keys of this outer dict should be the name of the tokens used by the lexer for these
    # instructions.
    PRODUCTIONS = {
        # Component map.
        # The priority setting is used to define the order in which objects are built into the
        # Python model by the parser within each type. This is imporant for e.g. cavities, which
        # rely on other components being defined first. Higher priorities are parsed first.
        # Note that the types are built in different orders: components, then commands, then
        # actions. That means that a component with priority 0 (lowest) is still built before a
        # command with priority > 0.
        "COMPONENT": [
            # Components.
            ElementProdSpec(
                "beam_splitter",
                ptype=components.Beamsplitter,
                aliases=["bs"],
                priority=10,
            ),
            ElementProdSpec(
                "cavity", ptype=components.Cavity, aliases=["cav"], priority=5
            ),
            ElementProdSpec(
                "directional_beam_splitter",
                ptype=components.DirectionalBeamsplitter,
                aliases=["dbs"],
                priority=10,
            ),
            ElementProdSpec(
                "isolator", ptype=components.Isolator, aliases=["isol"], priority=10
            ),
            ElementProdSpec(
                "laser", ptype=components.Laser, aliases=["l"], priority=10
            ),
            ElementProdSpec("lens", ptype=components.Lens, priority=10,),
            ElementProdSpec(
                "mirror", ptype=components.Mirror, aliases=["m"], priority=10
            ),
            ElementProdSpec(
                "modulator", ptype=components.Modulator, aliases=["mod"], priority=10
            ),
            ElementProdSpec("photodiode", ptype=components.Photodiode, priority=10),
            ElementProdSpec("nothing", ptype=components.Nothing, priority=10),
            ElementProdSpec(
                "signal_generator",
                ptype=components.SignalGenerator,
                aliases=["sgen"],
                priority=10,
            ),
            ElementProdSpec("space", ptype=components.Space, aliases=["s"], priority=5),
            ElementProdSpec(
                "variable", ptype=components.Variable, aliases=["var"], priority=10
            ),
            # Detectors.
            ElementProdSpec(
                "amplitude_detector",
                ptype=detectors.AmplitudeDetector,
                aliases=["ad"],
                priority=5,
            ),
            ElementProdSpec(
                "beam_property_detector",
                ptype=detectors.BeamPropertyDetector,
                aliases=["bp"],
                priority=5,
            ),
            ElementProdSpec("ccd", ptype=detectors.CCD, priority=5),
            ElementProdSpec("ccdline", ptype=detectors.CCDScanLine, priority=5),
            ElementProdSpec("ccdpx", ptype=detectors.CCDPixel, priority=5),
            ElementProdSpec("cp", ptype=detectors.CavityPropertyDetector, priority=5),
            ElementProdSpec("fcam", ptype=detectors.FieldCamera, priority=5),
            ElementProdSpec("fline", ptype=detectors.FieldScanLine, priority=5),
            ElementProdSpec("fpx", ptype=detectors.FieldPixel, priority=5),
            ElementProdSpec(
                "motion_detector",
                ptype=detectors.MotionDetector,
                aliases=["xd"],
                priority=5,
            ),
            ElementProdSpec(
                "power_detector",
                ptype=detectors.PowerDetector,
                aliases=["pd"],
                priority=5,
            ),
            ElementProdSpec(
                "power_detector_1",
                ptype=detectors.PowerDetectorDemod1,
                aliases=["pd1"],
                priority=5,
            ),
            ElementProdSpec(
                "quantum_noise_detector",
                ptype=None,  # Not implemented yet.
                aliases=["qd"],
                priority=5,
            ),
            ElementProdSpec(
                "quantum_shot_noise_detector",
                ptype=None,  # Not implemented yet.
                priority=5,
            ),
            ElementProdSpec("splitpd", ptype=detectors.SplitPD, priority=5),
            # Lock.
            ElementProdSpec("lock", ptype=locks.Lock, priority=5),
            # Gauss.
            ElementProdSpec("gauss", ptype=gaussian.Gauss, priority=5),
        ],
        # Commands that don't construct a component, but perform some other function (and hence
        # don't have a mandatory name parameter).
        "COMMAND": [
            ProdSpec("fsig", get=lambda model: model.fsig, create=_set_model_fsig,),
            ProdSpec(
                "lambda", get=lambda model: model.lambda0, create=_set_model_lambda0,
            ),
            ProdSpec(
                "maxtem",
                get=lambda model: model.maxtem,
                create=lambda model, value: setattr(model, "maxtem", value),
            ),
            ProdSpec("modes", get=lambda model: model.homs, create=_set_model_modes,),
            ProdSpec(
                "startnode",
                get=lambda model: model.startnode,
                create=lambda model, node: setattr(model, "startnode", node),
            ),
        ],
        # Action instructions.
        "ACTION": [
            # Group actions.
            ActionProdSpec("parallel", ptype=analysis.actions.Parallel,),
            ActionProdSpec("serial", ptype=analysis.actions.Serial,),
            # Axes.
            ActionProdSpec("noxaxis", ptype=analysis.actions.Noxaxis,),
            ActionProdSpec("xaxis", ptype=analysis.actions.Xaxis,),
            ActionProdSpec("x2axis", ptype=analysis.actions.X2axis,),
            ActionProdSpec("x3axis", ptype=analysis.actions.X3axis,),
            # Model physics.
            ActionProdSpec("abcd", ptype=analysis.actions.ABCD,),
            ActionProdSpec("beam_trace", ptype=analysis.actions.BeamTrace,),
            ActionProdSpec("utility_trace", ptype=analysis.actions.UtilityTrace,),
            # Utilities.
            ActionProdSpec("debug", ptype=analysis.actions.Debug,),
            ActionProdSpec("folder", ptype=analysis.actions.Folder,),
            ActionProdSpec(
                "incrementing_folder", ptype=analysis.actions.IncrementingFolder,
            ),
            ActionProdSpec("plot", ptype=analysis.actions.Plot,),
            ActionProdSpec("print", ptype=analysis.actions.Printer,),
            ActionProdSpec("print_model", ptype=analysis.actions.PrintModel,),
            ActionProdSpec("print_solution", ptype=analysis.actions.PrintSolution,),
            ActionProdSpec("print_attr", ptype=analysis.actions.PrintAttr,),
            ActionProdSpec("repr_attr", ptype=analysis.actions.ReprAttr,),
        ],
    }
