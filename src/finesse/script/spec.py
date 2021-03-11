import abc
from inspect import Parameter
from difflib import get_close_matches
import logging
from collections import ChainMap
from .. import Model, components, detectors, locks, symbols
from ..components import mechanical, electronics
from ..components.ligo import suspensions as ligo
from ..analysis import actions
from ..analysis import noise
from ..frequency import Fsig
from .adapter import ElementAdapter, CommandAdapter, AnalysisAdapter


LOGGER = logging.getLogger(__name__)


def get_fsig(model):
    if model.fsig.f.value is None:
        return

    return [([model.fsig.f], {})]


def set_fsig(model, args, kwargs):
    if len(args) + len(kwargs) != 1:
        raise ValueError("Exactly 1 argument must be specified for 'fsig'")
    model.fsig.f = args[0] if args else kwargs.popitem()[1]


def get_lambda0(model):
    return [([model.lambda0], {})]


def set_lambda0(model, args, kwargs):
    assert not kwargs
    assert len(args) == 1
    model.lambda0 = args[0]


def get_modes(model):
    modes = model.modes_setting

    # Filter out empty values.
    modes = {key: value for key, value in modes.items() if value is not None}

    if not modes:
        return

    return [([], modes)]


def set_modes(model, args, kwargs):
    model.select_modes(*args, **kwargs)


def set_link(model, args, kwargs):
    model.link(*args, **kwargs)


def get_intrix(model):
    if not model.input_matrix_dc:
        return

    # FIXME: implement proper getter
    raise NotImplementedError("intrix dumping not yet implemented")


def set_intrix(model, args, kwargs):
    assert not kwargs

    DOF = args[0]
    factors, readouts = args[1::2], args[2::2]
    if len(factors) != len(readouts):
        raise Exception("must specify 'factor, readout' pairs")
    for factor, readout in zip(factors, readouts):
        model.input_matrix_dc[DOF, readout] = factor


class BaseSpec(metaclass=abc.ABCMeta):
    """Empty language specification."""

    _SUPPORTED_CONSTANTS = {}
    _SUPPORTED_KEYWORDS = set()
    _SUPPORTED_UNARY_OPERATORS = {}
    _SUPPORTED_BINARY_OPERATORS = {}
    _SUPPORTED_EXPRESSION_FUNCTIONS = {}
    _DEFAULT_ELEMENTS = []
    _DEFAULT_COMMANDS = []
    _DEFAULT_ANALYSES = []

    def __init__(self):
        # Modifiable specifications. These are dynamically supported by the parser.
        self.elements = {}
        self.commands = {}
        self.analyses = {}

        # Fixed specifications. These are not modifiable by the user.
        self.constants = self._SUPPORTED_CONSTANTS
        self.keywords = self._SUPPORTED_KEYWORDS
        self.unary_operators = self._SUPPORTED_UNARY_OPERATORS
        self.binary_operators = self._SUPPORTED_BINARY_OPERATORS
        self.expression_functions = self._SUPPORTED_EXPRESSION_FUNCTIONS

        # Add support for the default directives.
        for elementdata in self._DEFAULT_ELEMENTS:
            self.register_element(*elementdata)
        for commanddata in self._DEFAULT_COMMANDS:
            self.register_command(*commanddata)
        for analysisdata in self._DEFAULT_ANALYSES:
            self.register_analysis(*analysisdata)

    @property
    def directives(self):
        """All top level parser directives."""
        return ChainMap(self.elements, self.commands, self.analyses)

    @property
    def reserved_names(self):
        """All reserved names.

        This is primarily useful for tests.
        """
        return list(self.keywords) + list(self.constants)

    def register_element(self, aliases, ptype, element_kwargs=None, overwrite=False):
        """Add support for a model element such as a component or detector.

        Parameters
        ----------
        aliases : str or sequence
            The element alias(es).

        ptype : :class:`.ModelElement`
            The element class.

        element_kwargs : mapping, optional
            Keyword arguments to pass to the adapter constructor; defaults to None.

        overwrite : bool, optional
            Overwrite elements with the same alises, if present. Defaults to False.
        """
        if element_kwargs is None:
            element_kwargs = {}

        adapter = ElementAdapter(aliases, ptype=ptype, **element_kwargs)

        for alias in adapter.aliases:
            if alias in self.elements:
                if overwrite:
                    LOGGER.info(
                        f"Overwriting existing element '{alias}' with {adapter}"
                    )
                else:
                    raise KeyError(
                        f"Element '{alias}' from {adapter} already exists (provided by "
                        f"{self.elements[alias]}). If you intend to overwrite the existing "
                        f"definition, set overwrite=True."
                    )

            self.elements[alias] = adapter

    def register_command(self, name, ptype, command_kwargs=None, overwrite=False):
        """Add parser and generator support for a command.

        Parameters
        ----------
        name : str
            The command name.

        ptype : type
            The command type. This is instantiated with the parsed parameters when the command is
            specified in kat script.

        command_kwargs : mapping, optional
            Keyword arguments to pass to the adapter constructor; defaults to None.

        overwrite : bool, optional
            Overwrite commands with the same aliases, if present. Defaults to False.
        """
        if command_kwargs is None:
            command_kwargs = {}

        adapter = CommandAdapter(name, ptype, **command_kwargs)

        if name in self.commands:
            if overwrite:
                LOGGER.info(f"Overwriting existing command '{name}' with {adapter}")
            else:
                raise KeyError(
                    f"Function '{name}' from {adapter} already exists (provided by "
                    f"{self.commands[name]}). If you intend to overwrite the existing "
                    f"definition, set overwrite=True."
                )

        self.commands[name] = adapter

    def register_analysis(self, name, ptype, analysis_kwargs=None, overwrite=False):
        """Add parser and generator support for an analysis.

        Parameters
        ----------
        name : str
            The analysis name.

        ptype : type
            The action type. This is instantiated with the parsed parameters when the analysis is
            specified in kat script.

        analysis_kwargs : mapping, optional
            Keyword arguments to pass to the adapter constructor; defaults to None.

        overwrite : bool, optional
            Overwrite analyses with the same aliases, if present. Defaults to False.
        """
        if analysis_kwargs is None:
            analysis_kwargs = {}

        adapter = AnalysisAdapter(name, ptype, **analysis_kwargs)

        if name in self.analyses:
            if overwrite:
                LOGGER.info(f"Overwriting existing analysis '{name}' with {adapter}")
            else:
                raise KeyError(
                    f"Analysis '{name}' from {adapter} already exists (provided by "
                    f"{self.analyses[name]}). If you intend to overwrite the existing "
                    f"definition, set overwrite=True."
                )

        self.analyses[name] = adapter

    def element_adapter_by_type(self, ptype):
        """Get element adapter given its Python type."""
        for adapter in self.elements.values():
            if adapter.ptype == ptype:
                return adapter

        raise ValueError(f"Could not find adapter for element '{ptype!r}'")

    def command_adapter_by_type(self, ptype):
        """Get command adapter given its Python type."""
        for adapter in self.commands.values():
            if adapter.ptype == ptype:
                return adapter

        raise ValueError(f"Could not find adapter for command '{ptype!r}'")

    def analysis_adapter_by_type(self, ptype):
        """Get analysis adapter given its Python type."""
        for adapter in self.analyses.values():
            if adapter.ptype == ptype:
                return adapter

        raise ValueError(f"Could not find adapter for analysis '{ptype!r}'")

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


class KatSpec(BaseSpec):
    """Kat language specification.

    This defines the available instructions for the parser and the adapters that convert them to and
    from Python models. The default instructions, actions and keywords are built into public
    properties which may be modified by users (e.g. to add support for custom commands). As such,
    the internal defaults (fields with names beginning `_DEFAULT_`) should not be modified after
    import.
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
        (("squeezer", "sq"), components.Squeezer),
        ("readout_dc", components.ReadoutDC),
        ("readout_rf", components.ReadoutRF),
        (("variable", "var"), components.Variable),
        (("optical_bandpass", "obp"), components.optical_bandpass.OpticalBandpassFilter),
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
                    "node": (("node", Parameter.POSITIONAL_OR_KEYWORD), {}),
                    # Map kwargs argument to Gauss._specified_params.
                    "kwargs": (("_specified_params", Parameter.VAR_KEYWORD), {}),
                },
            },
        ),
    ]

    # List of default function adapters.
    _DEFAULT_COMMANDS = [
        (
            # Fsig.
            # This technically sets a component (:class:`.finesse.frequency.Fsig`), but it's always
            # present in models so this is instead implemented as a command.
            "fsig",
            Fsig,
            {
                "singular": True,
                "callspec": {"exclude": ["self", "name"]},
                "arg_proxy_map": {
                    "value": (("f", Parameter.POSITIONAL_OR_KEYWORD), {}),
                },
                "getter_proxy": get_fsig,
                "setter_proxy": set_fsig,
            },
        ),
        (
            "lambda",
            Model.lambda0,
            {
                "singular": True,
                "callspec": {"exclude": ["self"]},
                "arg_proxy_map": {
                    "value": (("lambda0", Parameter.POSITIONAL_OR_KEYWORD), {}),
                },
                "getter_proxy": get_lambda0,
                "setter_proxy": set_lambda0,
            },
        ),
        (
            "modes",
            Model.select_modes,
            {
                "singular": True,
                "callspec": {"exclude": ["self"]},
                "arg_proxy_map": {
                    "value": (("lambda0", Parameter.POSITIONAL_OR_KEYWORD), {}),
                },
                "getter_proxy": get_modes,
                "setter_proxy": set_modes,
            },
        ),
        (
            "link",
            Model.link,
            {
                "singular": False,
                "callspec": {"exclude": ["self"]},
                "setter_proxy": set_link,
                "can_dump": False,
            },
        ),
        (
            "intrix",
            Model.input_matrix_dc,
            {
                "singular": False,
                "callspec": {"exclude": ["self"]},
                "getter_proxy": get_intrix,
                "setter_proxy": set_intrix,
            },
        ),
    ]

    _DEFAULT_ANALYSES = [
        # Group actions.
        ("parallel", actions.Parallel),
        ("series", actions.Series),
        # Axes.
        ("noxaxis", actions.Noxaxis),
        ("xaxis", actions.Xaxis),
        ("x2axis", actions.X2axis),
        ("x3axis", actions.X3axis),
        ("step", actions.StepParamND),
        # Model physics.
        ("noise_analysis", noise.NoiseAnalysis),
        ("abcd", actions.ABCD),
        ("beam_trace", actions.BeamTrace),
        # Utilities.
        ("debug", actions.Debug),
        ("plot", actions.Plot),
        ("print", actions.Printer),
        ("run_locks", actions.RunLocks),
        ("print_model", actions.PrintModel),
        ("print_model_attr", actions.PrintModelAttr),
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
        *detectors.bpdetector.BP_KEYWORDS.keys(),
        # Cavity properties (see :class:`finesse.detectors.compute.gaussian.CavityProperty`).
        *detectors.cavity_detector.CP_KEYWORDS.keys(),
    }

    _SUPPORTED_CONSTANTS = symbols.CONSTANTS

    _SUPPORTED_UNARY_OPERATORS = {
        "+": symbols.FUNCTIONS["pos"],
        "-": symbols.FUNCTIONS["neg"],
    }

    _SUPPORTED_BINARY_OPERATORS = {
        "+": symbols.OPERATORS["__add__"],
        "-": symbols.OPERATORS["__sub__"],
        "*": symbols.OPERATORS["__mul__"],
        "**": symbols.OPERATORS["__pow__"],
        "/": symbols.OPERATORS["__truediv__"],
        "//": symbols.OPERATORS["__floordiv__"],
    }

    # Built-in functions.
    _SUPPORTED_EXPRESSION_FUNCTIONS = symbols.FUNCTIONS
