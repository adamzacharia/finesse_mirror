"""Kat script generator."""

import logging
from datetime import datetime
from finesse import __version__
from finesse.script.base import BaseKatGenerator
from finesse.script.spec import KatSpec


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

    def _do_generate(self, model, include_meta=True):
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
            script_lines = self.element_script(element)
            if script_lines is not None:
                element_lines.extend(script_lines)

        if include_meta and element_lines:
            element_lines.insert(0, "# Elements")

        # Dump commands.
        command_lines = []
        for namespace, fields in self._kat_spec.fixed_field_namespaces.items():
            if namespace == "analysis":
                # Save the analysis for later.
                continue

            for field, spec in fields.items():
                LOGGER.debug(f"Dumping command '{namespace} {field}'")
                script_lines = self.command_script(model, namespace, field)
                if script_lines is not None:
                    command_lines.extend(script_lines)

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
                LOGGER.debug(f"Dumping analysis 'analysis {spec.name}'")
                script_lines = self.analysis_script(model.analysis)
                if script_lines is not None:
                    analysis_lines.extend(script_lines)

        if include_meta and analysis_lines:
            analysis_lines.insert(0, "# Analysis")

        return meta_lines + element_lines + command_lines + analysis_lines

    def element_script(self, element):
        _, spec = self._kat_spec.variable_field_spec_by_ptype(element.__class__)
        return spec.script(element)

    def command_script(self, model, namespace, field):
        spec = self._kat_spec.fixed_field_namespaces[namespace][field]
        return spec.script(model)

    def analysis_script(self, analysis):
        spec = self._kat_spec.fixed_field_spec_by_ptype("analysis", analysis.__class__)
        return spec.script(analysis)

    def meta_info(self):
        lines = []
        lines.append(f"# Finesse {__version__}")
        lines.append(f"# Generated {datetime.utcnow().isoformat()}")

        return lines
