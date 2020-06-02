"""Kat script generator."""

import logging
from datetime import datetime

from .. import __version__
from .base import BaseKatGenerator
from .spec import KatSpec


LOGGER = logging.getLogger(__name__)


class KatGenerator(BaseKatGenerator):
    """Kat script generator.

    This class uses the information defined in :class:`.KatSpec` to generate kat script from
    Finesse Python objects ("reverse" parsing).

    It also provides methods for generating kat script for single instructions, fuzzy matching of
    instructions, and other utilities.

    Notes
    -----
    This object should not maintain any model- or component-specific state.
    """

    # Model element types not dumped.
    IGNORED_ELEMENTS = [
        "Fsig",  # Models always contain an Fsig. The actual value is dumped as a command.
    ]

    # Action types not dumped.
    IGNORED_ACTIONS = [
        "Noxaxis",  # Noxaxis is assumed when there are is no analysis in a kat script.
    ]

    def __init__(self):
        super().__init__()
        self._command_type_spec_map = None
        self._element_type_spec_map = None
        self._action_type_spec_map = None

        self._kat_spec = KatSpec()

    def _do_generate(self, model, include_meta=True, **kwargs):
        """Generate kat script for the specified model.

        Parameters
        ----------
        model : :class:`.Model`
            The model to serialise.

        include_meta : bool, optional
            Include metadata in comments in the dumped script; defaults to True.

        Other Parameters
        ----------------
        full : bool, optional
            Include all supported model and element arguments in the dumped script, including
            defaults. By default this is False so only non-default values are dumped.

        template_flags, optional
            The template flags. If not specified, the template options are determined by the adapter
            type.

        Returns
        -------
        str
            The generated kat script.
        """
        meta_lines = []
        if include_meta:
            meta_lines.extend(self.meta_info())

        # Dump elements.
        element_lines = []
        for element in model.elements.values():
            if element.__class__.__name__ in self.IGNORED_ELEMENTS:
                LOGGER.debug(
                    f"Skipping element {element} because it is in the list of elements to ignore"
                )
                continue

            LOGGER.debug(f"Dumping element '{element.name}'")
            script_line = self.element_script(element, **kwargs)
            if script_line is not None:
                element_lines.append(script_line)

        if include_meta and element_lines:
            element_lines.insert(0, "# Elements")

        # Dump commands.
        command_lines = []
        for namespace, fields in self._kat_spec.fixed_field_adapters.items():
            if namespace == "analysis":
                # Save the analysis for later.
                continue

            for field, spec in fields.items():
                LOGGER.debug(f"Dumping command '{namespace} {field}'")
                script_line = self.command_script(model, namespace, field, **kwargs)
                if script_line is not None:
                    command_lines.append(script_line)

        if include_meta and command_lines:
            command_lines.insert(0, "# Commands")

        # Dump analysis.
        analysis_lines = []
        if model.analysis is not None:
            if model.analysis.__class__.__name__ in self.IGNORED_ACTIONS:
                LOGGER.debug(
                    f"Skipping root analysis {model.analysis} because it is in the list of "
                    f"actions to ignore"
                )
            else:
                LOGGER.debug(f"Dumping analysis 'analysis {spec.full_name}'")
                script_line = self.analysis_script(model.analysis, **kwargs)
                if script_line is not None:
                    analysis_lines.append(script_line)

        if include_meta and analysis_lines:
            analysis_lines.insert(0, "# Analysis")

        return meta_lines + element_lines + command_lines + analysis_lines

    def element_script(self, element, **kwargs):
        _, spec = self._kat_spec.variable_field_spec_by_ptype(element.__class__)
        return spec.script(element, **kwargs)

    def command_script(self, model, namespace, field, **kwargs):
        spec = self._kat_spec.fixed_field_adapters[namespace][field]
        return spec.script(model, **kwargs)

    def analysis_script(self, analysis, **kwargs):
        spec = self._kat_spec.fixed_field_spec_by_ptype("analysis", analysis.__class__)
        return spec.script(analysis, **kwargs)

    def meta_info(self):
        lines = []
        lines.append(f"# Finesse {__version__}")
        lines.append(f"# Generated {datetime.utcnow().isoformat()}")

        return lines
