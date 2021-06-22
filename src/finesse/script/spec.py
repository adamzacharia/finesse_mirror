"""Kat script specification.

This defines supported kat script syntax and maps it to Finesse Python classes via
adapters.
"""

import abc
import logging
import inspect
from typing import Any, Union
from dataclasses import dataclass
from collections import ChainMap
from .. import components, detectors, locks, symbols, frequency
from ..model import Model
from ..element import ModelElement
from ..components import mechanical, electronics
from ..components.ligo import suspensions as ligo
from ..analysis import actions, noise
from .adapter import ItemAdapter, ItemDumper, ItemFactory, ItemSetter, ItemDocumenter
from .util import (
    ParameterDump,
    SignatureArgumentMixin,
    SignatureAttributeParameterMixin,
    DocstringGetterMixin,
)


LOGGER = logging.getLogger(__name__)


class ElementDumper(SignatureAttributeParameterMixin, ItemDumper):
    """An object that when called returns the parameters and values that should be
    dumped to represent an object in KatScript."""

    def __init__(self, element_type):
        super().__init__(sigtype=element_type)

    def __call__(self, adapter, element):
        """Get parameter names, values and annotations from `container`.

        This is similar to :func:`inspect.signature`, but returns resolved annotations
        and detects when there is a getter proxy defined.

        Parameters
        ----------
        adapter : :class:`.ItemAdapter`
            The adapter corresponding to this getter.

        element : :class:`.ModelElement`
            The element.

        Returns
        -------
        :class:`.ElementDump`
            Object containing a mapping of keyword argument names to
            :class:`.ParameterDump` objects and whether they are all default values.
        """
        parameters = self.dump_parameters(adapter, element)

        return ElementDump(
            element=element,
            parameters=parameters,
            is_default=all(param.is_default for param in parameters.values()),
        )


@dataclass
class ElementDump:
    """A set of parameters and whether they are defaults."""

    element: ModelElement
    parameters: Union[list[ParameterDump], list[list[ParameterDump]]]
    is_default: bool


class AnalysisDumper(SignatureAttributeParameterMixin, ItemDumper):
    def __init__(self, analysis_type):
        super().__init__(sigtype=analysis_type)

    def __call__(self, adapter, analysis):
        parameters = self.dump_parameters(adapter, analysis)

        # An analysis is considered default if it's a Noxaxis (and for good measure, we
        # check that any parameters are themselves default, though there shouldn't be
        # any).
        is_default = (
            True
            and type(analysis) is actions.Noxaxis
            and all(param.is_default for param in parameters.values())
        )

        return AnalysisDump(
            analysis=analysis, parameters=parameters, is_default=is_default
        )


@dataclass
class AnalysisDump:
    """A set of parameters and whether they are defaults."""

    analysis: Any  # FIXME: We should have an Analysis type.
    parameters: Union[list[ParameterDump], list[list[ParameterDump]]]
    is_default: bool


class ElementFactory(ItemFactory):
    def __init__(self, element_type, last=False, **kwargs):
        super().__init__(**kwargs)
        self.element_type = element_type
        self.last = last

    def __call__(self, *args, **kwargs):
        return self.element_type(*args, **kwargs)


class ElementSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, element_type, **kwargs):
        super().__init__(
            sigtype=element_type.__init__, sig_exclude=["self", "name"], **kwargs
        )

    def __call__(self, model, item):
        model.add(item)


class AnalysisFactory(ItemFactory):
    def __init__(self, analysis_type, **kwargs):
        super().__init__(**kwargs)
        self.analysis_type = analysis_type

    def __call__(self, *args, **kwargs):
        return self.analysis_type(*args, **kwargs)


class AnalysisSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, analysis_type, **kwargs):
        super().__init__(sigtype=analysis_type.__init__, sig_exclude=["self"], **kwargs)

    def __call__(self, model, item):
        model.analysis = item


# class _GuassGetterProxy(GetterProxy):
#     def __call__(self, gauss):
#         # Use the :attr:`.Gauss._specified_params` attribute to dump the `kwargs`
#         # signature argument.
#         return (
#             False,
#             {
#                 "name": DumpParameter("name", gauss.name),
#                 "node": DumpParameter("node", gauss.node),
#                 **{k: DumpParameter(k, v) for k, v in gauss._specified_params.items()},
#             }
#         )


class ArgumentSyntaxMixin(SignatureArgumentMixin, metaclass=abc.ABCMeta):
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
                piece = name
            else:
                default = unbuilder.unbuild(param.default)
                piece = f"{name}={default}"

            pieces.append(piece)

        if has_var_positional:
            pieces.append("{arg1{ arg2{ ...}}}")
        if has_var_keyword:
            pieces.append("{kwarg1=value{ kwarg2=value{ ...}}}")

        return pieces


class ElementSyntaxMixin(ArgumentSyntaxMixin, metaclass=abc.ABCMeta):
    def _syntax(self, item_name, unbuilder, optional_as_positional):
        arguments = self.argument_syntax(
            unbuilder, optional_as_positional=optional_as_positional
        )
        return f"{item_name} name {' '.join(arguments)}"


class FunctionalSyntaxMixin(ArgumentSyntaxMixin, metaclass=abc.ABCMeta):
    def _syntax(self, item_name, unbuilder, optional_as_positional):
        arguments = self.argument_syntax(
            unbuilder, optional_as_positional=optional_as_positional
        )
        return f"{item_name}({', '.join(arguments)})"


class ElementDocumenter(DocstringGetterMixin, ElementSyntaxMixin, ItemDocumenter):
    def __init__(self, element_type, **kwargs):
        super().__init__(
            sigtype=element_type.__init__,
            sig_exclude=["self", "name"],
            doctype=element_type,
            **kwargs,
        )


class AnalysisDocumenter(DocstringGetterMixin, FunctionalSyntaxMixin, ItemDocumenter):
    def __init__(self, analysis_type, **kwargs):
        super().__init__(
            sigtype=analysis_type.__init__,
            sig_exclude=["self"],
            doctype=analysis_type,
            **kwargs,
        )


class CommandMethodDocumenter(
    DocstringGetterMixin, FunctionalSyntaxMixin, ItemDocumenter
):
    def __init__(self, method, **kwargs):
        super().__init__(sigtype=method, sig_exclude=["self"], doctype=method, **kwargs)


class CommandMethodDumper(SignatureArgumentMixin, ItemDumper):
    def __init__(self, method):
        super().__init__(sigtype=method)

    def __call__(self, adapter, model):
        parameters = self.arguments()

        return CommandDump(
            parameters=parameters,
            is_default=all(param.is_default for param in parameters.values()),
        )


class CommandMethodSetter(SignatureArgumentMixin, ItemSetter):
    def __init__(self, method, **kwargs):
        super().__init__(sigtype=method, sig_exclude=["self"], **kwargs)
        self._method = method

    def __call__(self, model, argskwargs):
        args, kwargs = argskwargs
        self._method(model, *args, **kwargs)


@dataclass
class CommandDump:
    """A set of parameters and whether they are defaults."""

    parameters: Union[list[ParameterDump], list[list[ParameterDump]]]
    is_default: bool


class FsigArgumentsMixin(metaclass=abc.ABCMeta):
    def arguments(self, **kwargs):
        # FIXME: these would ideally come from Fsig's constructor, but we can't inspect
        # Cython types.
        return {
            "f": inspect.Parameter("f", kind=inspect.Parameter.POSITIONAL_OR_KEYWORD)
        }


class FsigDumper(ItemDumper):
    def __call__(self, adapter, model):
        # FIXME: these would ideally come from Fsig's constructor, but we can't inspect
        # Cython types.
        default = None
        is_default = model.fsig.f.value == default
        parameters = {"f": ParameterDump("f", model.fsig.f, default=default)}

        return CommandDump(parameters=parameters, is_default=is_default)


class FsigSetter(FsigArgumentsMixin, ItemSetter):
    def __call__(self, model, argskwargs):
        args, kwargs = argskwargs
        allargs = list(args) + list(kwargs.values())
        assert len(allargs) == 1
        model.fsig.f = allargs[0]


class FsigDocumenter(FsigArgumentsMixin, CommandMethodDocumenter):
    def __init__(self, **kwargs):
        super().__init__(method=frequency.Fsig.__init__, **kwargs)


class ModesDumper(SignatureArgumentMixin, ItemDumper):
    def __init__(self):
        super().__init__(sigtype=Model.modes)

    def __call__(self, adapter, model):
        # Grab the values from :meth:`.Model.modes_setting` but grab the defaults from
        # the :meth:`.Model.modes` signature.
        sigparams = self.arguments()
        parameters = {
            key: ParameterDump(
                key, value, default=sigparams[key].default, kind=sigparams[key].kind
            )
            for key, value in model.modes_setting.items()
        }

        # The `modes` parameter accepts "off" via KatScript as the same meaning as the
        # Python default (`None`).
        try:
            is_off = parameters["modes"].casefold() == "off"
        except AttributeError:
            is_off = False

        is_default = (is_off or parameters["modes"].is_default) and all(
            param.is_default for param in parameters if param.name != "modes"
        )

        return CommandDump(parameters=parameters, is_default=is_default)


class TEMSetter(CommandMethodSetter):
    def __init__(self, **kwargs):
        super().__init__(method=components.Laser.tem, **kwargs)

    def __call__(self, _, argskwargs):
        args, kwargs = argskwargs
        laser, *args = args
        self._method(laser, *args, **kwargs)


# class _LambdaGetterProxy(GetterProxy):
#     def __call__(self, model):
#         default = config_instance()["constants"].getfloat("lambda0")
#         is_default = model.lambda0 == default
#         return (
#             is_default,
#             {"value": DumpParameter("value", model.lambda0, default=default)}
#         )


# class _IntrixGetterProxy(GetterProxy):
#     def __call__(self, model):
#         if not model.input_matrix_dc:
#             return

#         # FIXME: implement proper getter
#         raise NotImplementedError("intrix dumping not yet implemented")


# def _set_intrix(model, *args, **kwargs):
#     """Set input matrix."""
#     assert not kwargs

#     DOF = args[0]
#     factors, readouts = args[1::2], args[2::2]
#     if len(factors) != len(readouts):
#         raise Exception("must specify 'factor, readout' pairs")
#     for factor, readout in zip(factors, readouts):
#         model.input_matrix_dc[DOF, readout] = factor


# class _TEMGetterProxy(GetterProxy):
#     def __call__(self, model):
#         """(args, kwargs) tuples for each defined TEM mode."""
#         tems = []

#         parameters = inspect.signature(components.Laser.tem).parameters

#         for laser in model.get_elements_of_type(components.Laser):
#             for (n, m), (factor, phase) in laser.non_default_power_coeffs.items():
#                 tems.append(
#                     {
#                         "laser": DumpParameter("laser", laser),
#                         "n": DumpParameter(
#                             "n",
#                             n,
#                             default=parameters["n"].default,
#                             kind=parameters["n"].kind,
#                         ),
#                         "m": DumpParameter(
#                             "m",
#                             m,
#                             default=parameters["m"].default,
#                             kind=parameters["m"].kind,
#                         ),
#                         "factor": DumpParameter(
#                             "factor",
#                             factor,
#                             default=parameters["factor"].default,
#                             kind=parameters["factor"].kind,
#                         ),
#                         "phase": DumpParameter(
#                             "phase",
#                             phase,
#                             default=parameters["phase"].default,
#                             kind=parameters["phase"].kind,
#                         ),
#                     }
#                 )

#         is_default = not tems

#         return is_default, tems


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
        for adapter in self._DEFAULT_ELEMENTS:
            self.register_element(adapter)
        for adapter in self._DEFAULT_COMMANDS:
            self.register_command(adapter)
        for adapter in self._DEFAULT_ANALYSES:
            self.register_analysis(adapter)

    @property
    def directives(self):
        """All top level parser directives.

        :getter: Returns a mapping of top level parser directive aliases to
                 :class:`adapters <.ItemAdapter>`.
        :type: :class:`~collections.ChainMap`
        """
        # ChainMap yields in LIFO order so key order becomes elements, then commands,
        # then analyses. This order is relied upon by :func:`.syntax`.
        return ChainMap(self.analyses, self.commands, self.elements)

    @property
    def reserved_names(self):
        """All reserved names.

        This is primarily useful for tests.

        :getter: Returns the names reserved in the parser as special production types.
        :type: :class:`list`
        """
        return list(self.keywords) + list(self.constants)

    def _register_adapter(self, mapping, adapter, overwrite=False):
        for alias in adapter.aliases:
            if alias in mapping:
                if overwrite:
                    LOGGER.info(
                        f"overwriting existing {repr(alias)} with {repr(adapter)}"
                    )
                else:
                    raise KeyError(
                        f"{repr(alias)} from {repr(adapter)} already exists (provided "
                        f"by {mapping[alias]}). If you intend to overwrite the "
                        f"existing definition, set overwrite=True."
                    )

            mapping[alias] = adapter

    def register_element(self, adapter, **kwargs):
        """Add parser and generator support for a model element such as a component or
        detector.

        Parameters
        ----------
        adapter : :class:`.ItemAdapter`
            The element adapter.

        Other Parameters
        ----------------
        overwrite : bool, optional
            Overwrite elements with the same aliases, if present. If `False` and one of
            `adapter`'s aliases already exists, a :class:`KeyError` is raised.
            Defaults to `False`.
        """
        self._register_adapter(self.elements, adapter, **kwargs)

    def register_command(self, adapter, **kwargs):
        """Add parser and generator support for a command.

        Parameters
        ----------
        adapter : :class:`.ItemAdapter`
            The command adapter.

        Other Parameters
        ----------------
        overwrite : bool, optional
            Overwrite commands with the same aliases, if present. If `False` and one of
            `adapter`'s aliases already exists, a :class:`KeyError` is raised.
            Defaults to `False`.
        """
        self._register_adapter(self.commands, adapter, **kwargs)

    def register_analysis(self, adapter, **kwargs):
        """Add parser and generator support for an analysis.

        Parameters
        ----------
        adapter : :class:`.ItemAdapter`
            The analysis adapter.

        Other Parameters
        ----------------
        overwrite : bool, optional
            Overwrite analyses with the same aliases, if present. If `False` and one of
            `adapter`'s aliases already exists, a :class:`KeyError` is raised.
            Defaults to `False`.
        """
        self._register_adapter(self.analyses, adapter, **kwargs)

    def adapter_by_setter(self, setter):
        """Get adapter given its Python setter.

        Parameters
        ----------
        setter : type
            The setter to look up the adapter for.

        Returns
        -------
        :class:`.ItemAdapter`
            The adapter corresponding to `setter`.

        Raises
        ------
        ValueError
            If no adapter corresponding to `setter` could be found.
        """
        for adapter in self.directives.values():
            if adapter.setter == setter:
                return adapter

        raise ValueError(f"could not find adapter for {repr(setter)}")

    def match_fuzzy_directive(self, search, limit=3, cutoff=0.5):
        """Get the directives that most closely match the specified string.

        Parameters
        ----------
        search : str
            The directive to search for.

        limit : int, optional
            The maximum number of matches to return.

        cutoff : float, optional
            The cutoff below which to assume no match. This is the ratio as defined in
            the `Python documentation
            <https://docs.python.org/3/library/difflib.html#difflib.SequenceMatcher.ratio>`__.

        Returns
        -------
        list
            Up to `limit` closest matches.
        """
        from difflib import get_close_matches

        return get_close_matches(search, self.directives, n=limit, cutoff=cutoff)

    def type_descriptor(self, *args, **kwargs):
        """Get a descriptor for a type that's suitable for use in user feedback.

        This allows something other than Python class names to be displayed to the user
        inside error messages.

        Supports the same parameters as :meth:`dict.get`.
        """
        descriptors = {}
        return descriptors.get(*args, **kwargs)


class KatSpec(BaseSpec):
    """Kat language specification.

    This defines the available instructions for the parser and the adapters that convert
    them to and from Python models. The default instructions, actions and keywords are
    built into public properties which may be modified by users (e.g. to add support for
    custom commands). As such, the internal defaults (fields with names beginning
    `_DEFAULT_`) should not be modified after import.
    """

    _DEFAULT_ELEMENTS = [
        ## Components.
        ItemAdapter(
            full_name="amplifier",
            short_name="amp",
            getter=ElementDumper(electronics.Amplifier),
            factory=ElementFactory(electronics.Amplifier),
            setter=ElementSetter(electronics.Amplifier),
            documenter=ElementDocumenter(electronics.Amplifier),
        ),
        ItemAdapter(
            full_name="beamsplitter",
            short_name="bs",
            getter=ElementDumper(components.Beamsplitter),
            factory=ElementFactory(components.Beamsplitter),
            setter=ElementSetter(components.Beamsplitter),
            documenter=ElementDocumenter(components.Beamsplitter),
        ),
        # The cavity factory's `last` flag is set because cavities implicitly depend on
        # any nodes that appear in paths from their start ports back to themselves, so
        # their dependencies cannot be determined by the time the first set of elements
        # are built into the model. It is moved to the second build pass by this flag.
        ItemAdapter(
            full_name="cavity",
            short_name="cav",
            getter=ElementDumper(components.Cavity),
            factory=ElementFactory(components.Cavity, last=True),
            setter=ElementSetter(components.Cavity),
            documenter=ElementDocumenter(components.Cavity),
        ),
        ItemAdapter(
            full_name="degree_of_freedom",
            short_name="dof",
            getter=ElementDumper(components.DegreeOfFreedom),
            factory=ElementFactory(components.DegreeOfFreedom),
            setter=ElementSetter(components.DegreeOfFreedom),
            documenter=ElementDocumenter(components.DegreeOfFreedom),
        ),
        ItemAdapter(
            full_name="directional_beamsplitter",
            short_name="dbs",
            getter=ElementDumper(components.DirectionalBeamsplitter),
            factory=ElementFactory(components.DirectionalBeamsplitter),
            setter=ElementSetter(components.DirectionalBeamsplitter),
            documenter=ElementDocumenter(components.DirectionalBeamsplitter),
        ),
        ItemAdapter(
            full_name="filter_zpk",
            short_name="zpk",
            getter=ElementDumper(electronics.ZPKFilter),
            factory=ElementFactory(electronics.ZPKFilter),
            setter=ElementSetter(electronics.ZPKFilter),
            documenter=ElementDocumenter(electronics.ZPKFilter),
        ),
        ItemAdapter(
            full_name="filter_butter",
            short_name="butter",
            getter=ElementDumper(electronics.ButterFilter),
            factory=ElementFactory(electronics.ButterFilter),
            setter=ElementSetter(electronics.ButterFilter),
            documenter=ElementDocumenter(electronics.ButterFilter),
        ),
        ItemAdapter(
            full_name="filter_cheby1",
            short_name="cheby1",
            getter=ElementDumper(electronics.Cheby1Filter),
            factory=ElementFactory(electronics.Cheby1Filter),
            setter=ElementSetter(electronics.Cheby1Filter),
            documenter=ElementDocumenter(electronics.Cheby1Filter),
        ),
        ItemAdapter(
            full_name="isolator",
            short_name="isol",
            getter=ElementDumper(components.Isolator),
            factory=ElementFactory(components.Isolator),
            setter=ElementSetter(components.Isolator),
            documenter=ElementDocumenter(components.Isolator),
        ),
        ItemAdapter(
            full_name="laser",
            short_name="l",
            getter=ElementDumper(components.Laser),
            factory=ElementFactory(components.Laser),
            setter=ElementSetter(components.Laser),
            documenter=ElementDocumenter(components.Laser),
        ),
        ItemAdapter(
            full_name="lens",
            getter=ElementDumper(components.Lens),
            factory=ElementFactory(components.Lens),
            setter=ElementSetter(components.Lens),
            documenter=ElementDocumenter(components.Lens),
        ),
        ItemAdapter(
            full_name="mirror",
            short_name="m",
            getter=ElementDumper(components.Mirror),
            factory=ElementFactory(components.Mirror),
            setter=ElementSetter(components.Mirror),
            documenter=ElementDocumenter(components.Mirror),
        ),
        ItemAdapter(
            full_name="modulator",
            short_name="mod",
            getter=ElementDumper(components.Modulator),
            factory=ElementFactory(components.Modulator),
            setter=ElementSetter(components.Modulator),
            documenter=ElementDocumenter(components.Modulator),
        ),
        ItemAdapter(
            full_name="optical_bandpass",
            short_name="obp",
            getter=ElementDumper(components.optical_bandpass.OpticalBandpassFilter),
            factory=ElementFactory(components.optical_bandpass.OpticalBandpassFilter),
            setter=ElementSetter(components.optical_bandpass.OpticalBandpassFilter),
            documenter=ElementDocumenter(
                components.optical_bandpass.OpticalBandpassFilter
            ),
        ),
        ItemAdapter(
            full_name="squeezer",
            short_name="sq",
            getter=ElementDumper(components.Squeezer),
            factory=ElementFactory(components.Squeezer),
            setter=ElementSetter(components.Squeezer),
            documenter=ElementDocumenter(components.Squeezer),
        ),
        ItemAdapter(
            full_name="readout_dc",
            getter=ElementDumper(components.ReadoutDC),
            factory=ElementFactory(components.ReadoutDC),
            setter=ElementSetter(components.ReadoutDC),
            documenter=ElementDocumenter(components.ReadoutDC),
        ),
        ItemAdapter(
            full_name="readout_rf",
            getter=ElementDumper(components.ReadoutRF),
            factory=ElementFactory(components.ReadoutRF),
            setter=ElementSetter(components.ReadoutRF),
            documenter=ElementDocumenter(components.ReadoutRF),
        ),
        ItemAdapter(
            full_name="variable",
            short_name="var",
            getter=ElementDumper(components.Variable),
            factory=ElementFactory(components.Variable),
            setter=ElementSetter(components.Variable),
            documenter=ElementDocumenter(components.Variable),
        ),
        ItemAdapter(
            full_name="signal_generator",
            short_name="sgen",
            getter=ElementDumper(components.SignalGenerator),
            factory=ElementFactory(components.SignalGenerator),
            setter=ElementSetter(components.SignalGenerator),
            documenter=ElementDocumenter(components.SignalGenerator),
        ),
        ItemAdapter(
            full_name="zpk_actuator",
            short_name="actuator",
            getter=ElementDumper(electronics.ZPKNodeActuator),
            factory=ElementFactory(electronics.ZPKNodeActuator),
            setter=ElementSetter(electronics.ZPKNodeActuator),
            documenter=ElementDocumenter(electronics.ZPKNodeActuator),
        ),
        ## Detectors.
        ItemAdapter(
            full_name="amplitude_detector",
            short_name="ad",
            getter=ElementDumper(detectors.AmplitudeDetector),
            factory=ElementFactory(detectors.AmplitudeDetector),
            setter=ElementSetter(detectors.AmplitudeDetector),
            documenter=ElementDocumenter(detectors.AmplitudeDetector),
        ),
        ItemAdapter(
            full_name="astigd",
            getter=ElementDumper(detectors.AstigmatismDetector),
            factory=ElementFactory(detectors.AstigmatismDetector),
            setter=ElementSetter(detectors.AstigmatismDetector),
            documenter=ElementDocumenter(detectors.AstigmatismDetector),
        ),
        ItemAdapter(
            full_name="beam_property_detector",
            short_name="bp",
            getter=ElementDumper(detectors.BeamPropertyDetector),
            factory=ElementFactory(detectors.BeamPropertyDetector),
            setter=ElementSetter(detectors.BeamPropertyDetector),
            documenter=ElementDocumenter(detectors.BeamPropertyDetector),
        ),
        ItemAdapter(
            full_name="ccd",
            getter=ElementDumper(detectors.CCD),
            factory=ElementFactory(detectors.CCD),
            setter=ElementSetter(detectors.CCD),
            documenter=ElementDocumenter(detectors.CCD),
        ),
        ItemAdapter(
            full_name="ccdline",
            getter=ElementDumper(detectors.CCDScanLine),
            factory=ElementFactory(detectors.CCDScanLine),
            setter=ElementSetter(detectors.CCDScanLine),
            documenter=ElementDocumenter(detectors.CCDScanLine),
        ),
        ItemAdapter(
            full_name="ccdpx",
            getter=ElementDumper(detectors.CCDPixel),
            factory=ElementFactory(detectors.CCDPixel),
            setter=ElementSetter(detectors.CCDPixel),
            documenter=ElementDocumenter(detectors.CCDPixel),
        ),
        ItemAdapter(
            full_name="cavity_property_detector",
            short_name="cp",
            getter=ElementDumper(detectors.CavityPropertyDetector),
            factory=ElementFactory(detectors.CavityPropertyDetector),
            setter=ElementSetter(detectors.CavityPropertyDetector),
            documenter=ElementDocumenter(detectors.CavityPropertyDetector),
        ),
        ItemAdapter(
            full_name="fcam",
            getter=ElementDumper(detectors.FieldCamera),
            factory=ElementFactory(detectors.FieldCamera),
            setter=ElementSetter(detectors.FieldCamera),
            documenter=ElementDocumenter(detectors.FieldCamera),
        ),
        ItemAdapter(
            full_name="fline",
            getter=ElementDumper(detectors.FieldScanLine),
            factory=ElementFactory(detectors.FieldScanLine),
            setter=ElementSetter(detectors.FieldScanLine),
            documenter=ElementDocumenter(detectors.FieldScanLine),
        ),
        ItemAdapter(
            full_name="fpx",
            getter=ElementDumper(detectors.FieldPixel),
            factory=ElementFactory(detectors.FieldPixel),
            setter=ElementSetter(detectors.FieldPixel),
            documenter=ElementDocumenter(detectors.FieldPixel),
        ),
        # The gouy detector factory's `last` flag is set it implicitly depends on any
        # nodes that appear in the path from its start port back to itself, so its
        # dependencies cannot be determined by the time the first set of elements are
        # built into the model. It is moved to the second build pass by this flag.
        ItemAdapter(
            full_name="gouy",
            getter=ElementDumper(detectors.Gouy),
            factory=ElementFactory(detectors.Gouy, last=True),
            setter=ElementSetter(detectors.Gouy),
            documenter=ElementDocumenter(detectors.Gouy),
        ),
        ItemAdapter(
            full_name="knmd",
            getter=ElementDumper(detectors.KnmDetector),
            factory=ElementFactory(detectors.KnmDetector),
            setter=ElementSetter(detectors.KnmDetector),
            documenter=ElementDocumenter(detectors.KnmDetector),
        ),
        ItemAdapter(
            full_name="mmd",
            getter=ElementDumper(detectors.ModeMismatchDetector),
            factory=ElementFactory(detectors.ModeMismatchDetector),
            setter=ElementSetter(detectors.ModeMismatchDetector),
            documenter=ElementDocumenter(detectors.ModeMismatchDetector),
        ),
        ItemAdapter(
            full_name="motion_detector",
            short_name="xd",
            getter=ElementDumper(detectors.MotionDetector),
            factory=ElementFactory(detectors.MotionDetector),
            setter=ElementSetter(detectors.MotionDetector),
            documenter=ElementDocumenter(detectors.MotionDetector),
        ),
        ItemAdapter(
            full_name="power_detector_dc",
            short_name="pd",
            getter=ElementDumper(detectors.PowerDetector),
            factory=ElementFactory(detectors.PowerDetector),
            setter=ElementSetter(detectors.PowerDetector),
            documenter=ElementDocumenter(detectors.PowerDetector),
        ),
        ItemAdapter(
            full_name="power_detector_demod_1",
            short_name="pd1",
            getter=ElementDumper(detectors.PowerDetectorDemod1),
            factory=ElementFactory(detectors.PowerDetectorDemod1),
            setter=ElementSetter(detectors.PowerDetectorDemod1),
            documenter=ElementDocumenter(detectors.PowerDetectorDemod1),
        ),
        ItemAdapter(
            full_name="power_detector_demod_2",
            short_name="pd2",
            getter=ElementDumper(detectors.PowerDetectorDemod2),
            factory=ElementFactory(detectors.PowerDetectorDemod2),
            setter=ElementSetter(detectors.PowerDetectorDemod2),
            documenter=ElementDocumenter(detectors.PowerDetectorDemod2),
        ),
        ItemAdapter(
            full_name="quantum_noise_detector",
            short_name="qnoised",
            getter=ElementDumper(detectors.QuantumNoiseDetector),
            factory=ElementFactory(detectors.QuantumNoiseDetector),
            setter=ElementSetter(detectors.QuantumNoiseDetector),
            documenter=ElementDocumenter(detectors.QuantumNoiseDetector),
        ),
        ItemAdapter(
            full_name="quantum_noise_detector_demod_1",
            short_name="qnoised1",
            getter=ElementDumper(detectors.QuantumNoiseDetectorDemod1),
            factory=ElementFactory(detectors.QuantumNoiseDetectorDemod1),
            setter=ElementSetter(detectors.QuantumNoiseDetectorDemod1),
            documenter=ElementDocumenter(detectors.QuantumNoiseDetectorDemod1),
        ),
        ItemAdapter(
            full_name="quantum_noise_detector_demod_2",
            short_name="qnoised2",
            getter=ElementDumper(detectors.QuantumNoiseDetectorDemod2),
            factory=ElementFactory(detectors.QuantumNoiseDetectorDemod2),
            setter=ElementSetter(detectors.QuantumNoiseDetectorDemod2),
            documenter=ElementDocumenter(detectors.QuantumNoiseDetectorDemod2),
        ),
        ItemAdapter(
            full_name="quantum_shot_noise_detector",
            short_name="qshot",
            getter=ElementDumper(detectors.QuantumShotNoiseDetector),
            factory=ElementFactory(detectors.QuantumShotNoiseDetector),
            setter=ElementSetter(detectors.QuantumShotNoiseDetector),
            documenter=ElementDocumenter(detectors.QuantumShotNoiseDetector),
        ),
        ItemAdapter(
            full_name="quantum_shot_noise_detector_demod_1",
            short_name="qshot1",
            getter=ElementDumper(detectors.QuantumShotNoiseDetectorDemod1),
            factory=ElementFactory(detectors.QuantumShotNoiseDetectorDemod1),
            setter=ElementSetter(detectors.QuantumShotNoiseDetectorDemod1),
            documenter=ElementDocumenter(detectors.QuantumShotNoiseDetectorDemod1),
        ),
        ItemAdapter(
            full_name="quantum_shot_noise_detector_demod_2",
            short_name="qshot2",
            getter=ElementDumper(detectors.QuantumShotNoiseDetectorDemod2),
            factory=ElementFactory(detectors.QuantumShotNoiseDetectorDemod2),
            setter=ElementSetter(detectors.QuantumShotNoiseDetectorDemod2),
            documenter=ElementDocumenter(detectors.QuantumShotNoiseDetectorDemod2),
        ),
        ## Connectors.
        ItemAdapter(
            full_name="space",
            short_name="s",
            getter=ElementDumper(components.Space),
            factory=ElementFactory(components.Space),
            setter=ElementSetter(components.Space),
            documenter=ElementDocumenter(components.Space),
        ),
        ItemAdapter(
            full_name="nothing",
            getter=ElementDumper(components.Nothing),
            factory=ElementFactory(components.Nothing),
            setter=ElementSetter(components.Nothing),
            documenter=ElementDocumenter(components.Nothing),
        ),
        ## Mechanics.
        ItemAdapter(
            full_name="free_mass",
            getter=ElementDumper(mechanical.FreeMass),
            factory=ElementFactory(mechanical.FreeMass),
            setter=ElementSetter(mechanical.FreeMass),
            documenter=ElementDocumenter(mechanical.FreeMass),
        ),
        ItemAdapter(
            full_name="pendulum",
            getter=ElementDumper(mechanical.Pendulum),
            factory=ElementFactory(mechanical.Pendulum),
            setter=ElementSetter(mechanical.Pendulum),
            documenter=ElementDocumenter(mechanical.Pendulum),
        ),
        ItemAdapter(
            full_name="ligo_triple",
            getter=ElementDumper(ligo.LIGOTripleSuspension),
            factory=ElementFactory(ligo.LIGOTripleSuspension),
            setter=ElementSetter(ligo.LIGOTripleSuspension),
            documenter=ElementDocumenter(ligo.LIGOTripleSuspension),
        ),
        ItemAdapter(
            full_name="ligo_quad",
            getter=ElementDumper(ligo.LIGOQuadSuspension),
            factory=ElementFactory(ligo.LIGOQuadSuspension),
            setter=ElementSetter(ligo.LIGOQuadSuspension),
            documenter=ElementDocumenter(ligo.LIGOQuadSuspension),
        ),
        ## Lock.
        ItemAdapter(
            full_name="lock",
            getter=ElementDumper(locks.Lock),
            factory=ElementFactory(locks.Lock),
            setter=ElementSetter(locks.Lock),
            documenter=ElementDocumenter(locks.Lock),
        ),
        ## Noise.
        ItemAdapter(
            full_name="noise",
            getter=ElementDumper(noise.ClassicalNoise),
            factory=ElementFactory(noise.ClassicalNoise),
            setter=ElementSetter(noise.ClassicalNoise),
            documenter=ElementDocumenter(noise.ClassicalNoise),
        ),
        ## Gauss.
        ItemAdapter(
            full_name="gauss",
            getter=ElementDumper(components.Gauss),
            factory=ElementFactory(components.Gauss),
            setter=ElementSetter(components.Gauss),
            documenter=ElementDocumenter(components.Gauss),
        ),
    ]

    _DEFAULT_COMMANDS = [
        ItemAdapter(
            full_name="fsig",
            getter=FsigDumper(),
            setter=FsigSetter(),
            documenter=FsigDocumenter(),
            singular=True,
        ),
        ItemAdapter(
            full_name="lambda",
            getter=CommandMethodDumper(Model.lambda0.fget),
            setter=CommandMethodSetter(Model.lambda0.fset),
            documenter=CommandMethodDocumenter(Model.lambda0.fset),
            singular=True,
        ),
        ItemAdapter(
            full_name="modes",
            getter=ModesDumper(),
            setter=CommandMethodSetter(Model.modes),
            documenter=CommandMethodDocumenter(Model.modes),
            singular=True,
        ),
        ItemAdapter(
            full_name="link",
            setter=CommandMethodSetter(Model.link),
            documenter=CommandMethodDocumenter(Model.link),
        ),
        # ItemAdapter(full_name="intrix"),
        # TEM command dumping happens in laser getter.
        ItemAdapter(
            full_name="tem",
            setter=TEMSetter(),
            documenter=CommandMethodDocumenter(components.Laser.tem),
        ),
    ]

    _DEFAULT_ANALYSES = [
        ## Group actions.
        ItemAdapter(
            full_name="parallel",
            getter=AnalysisDumper(actions.Parallel),
            factory=AnalysisFactory(actions.Parallel),
            setter=AnalysisSetter(actions.Parallel),
            documenter=AnalysisDocumenter(actions.Parallel),
        ),
        ItemAdapter(
            full_name="series",
            getter=AnalysisDumper(actions.Series),
            factory=AnalysisFactory(actions.Series),
            setter=AnalysisSetter(actions.Series),
            documenter=AnalysisDocumenter(actions.Series),
        ),
        ## Axes.
        ItemAdapter(
            full_name="noxaxis",
            getter=AnalysisDumper(actions.Noxaxis),
            factory=AnalysisFactory(actions.Noxaxis),
            setter=AnalysisSetter(actions.Noxaxis),
            documenter=AnalysisDocumenter(actions.Noxaxis),
        ),
        ItemAdapter(
            full_name="xaxis",
            getter=AnalysisDumper(actions.Xaxis),
            factory=AnalysisFactory(actions.Xaxis),
            setter=AnalysisSetter(actions.Xaxis),
            documenter=AnalysisDocumenter(actions.Xaxis),
        ),
        ItemAdapter(
            full_name="x2axis",
            getter=AnalysisDumper(actions.X2axis),
            factory=AnalysisFactory(actions.X2axis),
            setter=AnalysisSetter(actions.X2axis),
            documenter=AnalysisDocumenter(actions.X2axis),
        ),
        ItemAdapter(
            full_name="x3axis",
            getter=AnalysisDumper(actions.X3axis),
            factory=AnalysisFactory(actions.X3axis),
            setter=AnalysisSetter(actions.X3axis),
            documenter=AnalysisDocumenter(actions.X3axis),
        ),
        ItemAdapter(
            full_name="sweep",
            getter=AnalysisDumper(actions.Sweep),
            factory=AnalysisFactory(actions.Sweep),
            setter=AnalysisSetter(actions.Sweep),
            documenter=AnalysisDocumenter(actions.Sweep),
        ),
        ItemAdapter(
            full_name="change",
            getter=AnalysisDumper(actions.Change),
            factory=AnalysisFactory(actions.Change),
            setter=AnalysisSetter(actions.Change),
            documenter=AnalysisDocumenter(actions.Change),
        ),
        ItemAdapter(
            full_name="frequency_response",
            short_name="freqresp",
            getter=AnalysisDumper(actions.FrequencyResponse),
            factory=AnalysisFactory(actions.FrequencyResponse),
            setter=AnalysisSetter(actions.FrequencyResponse),
            documenter=AnalysisDocumenter(actions.FrequencyResponse),
        ),
        ItemAdapter(
            full_name="opt_rf_readout_phase",
            getter=AnalysisDumper(actions.OptimiseRFReadoutPhaseDC),
            factory=AnalysisFactory(actions.OptimiseRFReadoutPhaseDC),
            setter=AnalysisSetter(actions.OptimiseRFReadoutPhaseDC),
            documenter=AnalysisDocumenter(actions.OptimiseRFReadoutPhaseDC),
        ),
        ItemAdapter(
            full_name="sensing_matrix_dc",
            getter=AnalysisDumper(actions.SensingMatrixDC),
            factory=AnalysisFactory(actions.SensingMatrixDC),
            setter=AnalysisSetter(actions.SensingMatrixDC),
            documenter=AnalysisDocumenter(actions.SensingMatrixDC),
        ),
        ## Model physics.
        ItemAdapter(
            full_name="abcd",
            getter=AnalysisDumper(actions.ABCD),
            factory=AnalysisFactory(actions.ABCD),
            setter=AnalysisSetter(actions.ABCD),
            documenter=AnalysisDocumenter(actions.ABCD),
        ),
        ItemAdapter(
            full_name="beam_trace",
            getter=AnalysisDumper(actions.BeamTrace),
            factory=AnalysisFactory(actions.BeamTrace),
            setter=AnalysisSetter(actions.BeamTrace),
            documenter=AnalysisDocumenter(actions.BeamTrace),
        ),
        ItemAdapter(
            full_name="propagate_beam",
            getter=AnalysisDumper(actions.PropagateBeam),
            factory=AnalysisFactory(actions.PropagateBeam),
            setter=AnalysisSetter(actions.PropagateBeam),
            documenter=AnalysisDocumenter(actions.PropagateBeam),
        ),
        ItemAdapter(
            full_name="propagate_beam_astig",
            getter=AnalysisDumper(actions.PropagateAstigmaticBeam),
            factory=AnalysisFactory(actions.PropagateAstigmaticBeam),
            setter=AnalysisSetter(actions.PropagateAstigmaticBeam),
            documenter=AnalysisDocumenter(actions.PropagateAstigmaticBeam),
        ),
        ## Utilities.
        ItemAdapter(
            full_name="debug",
            getter=AnalysisDumper(actions.Debug),
            factory=AnalysisFactory(actions.Debug),
            setter=AnalysisSetter(actions.Debug),
            documenter=AnalysisDocumenter(actions.Debug),
        ),
        ItemAdapter(
            full_name="plot",
            getter=AnalysisDumper(actions.Plot),
            factory=AnalysisFactory(actions.Plot),
            setter=AnalysisSetter(actions.Plot),
            documenter=AnalysisDocumenter(actions.Plot),
        ),
        ItemAdapter(
            full_name="print",
            getter=AnalysisDumper(actions.Printer),
            factory=AnalysisFactory(actions.Printer),
            setter=AnalysisSetter(actions.Printer),
            documenter=AnalysisDocumenter(actions.Printer),
        ),
        ItemAdapter(
            full_name="run_locks",
            getter=AnalysisDumper(actions.RunLocks),
            factory=AnalysisFactory(actions.RunLocks),
            setter=AnalysisSetter(actions.RunLocks),
            documenter=AnalysisDocumenter(actions.RunLocks),
        ),
        ItemAdapter(
            full_name="noise_projection",
            getter=AnalysisDumper(actions.NoiseProjection),
            factory=AnalysisFactory(actions.NoiseProjection),
            setter=AnalysisSetter(actions.NoiseProjection),
            documenter=AnalysisDocumenter(actions.NoiseProjection),
        ),
        ItemAdapter(
            full_name="print_model",
            getter=AnalysisDumper(actions.PrintModel),
            factory=AnalysisFactory(actions.PrintModel),
            setter=AnalysisSetter(actions.PrintModel),
            documenter=AnalysisDocumenter(actions.PrintModel),
        ),
        ItemAdapter(
            full_name="print_model_attr",
            getter=AnalysisDumper(actions.PrintModelAttr),
            factory=AnalysisFactory(actions.PrintModelAttr),
            setter=AnalysisSetter(actions.PrintModelAttr),
            documenter=AnalysisDocumenter(actions.PrintModelAttr),
        ),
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
        "single",
        "xsplit",
        "ysplit",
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

    def type_descriptor(self, _type, default=None):
        # This function is typically only needed by error handling code, so import
        # required types on first call.
        from ..components.node import Node, Port

        descriptors = {
            str: "string",
            int: "integer",
            float: "floating point",
            complex: "complex",
            Node: "node",
            Port: "port",
        }

        return descriptors.get(_type, default)
