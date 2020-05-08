"""Kat script generator."""

import logging
from finesse.script.base import BaseKatGenerator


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
        "Fsig",  # Models always contain an Fsig.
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

    def _do_generate(self, model, include_meta=True):
        lines = []

        # TODO: add meta data like Finesse version if include_meta=True.

        # Dump commands.
        for spec in self.command_specs:
            line = spec.canonical_script(containing_object=model)
            if line is not None:
                lines.append(line)

        # Dump elements.
        for element in model.elements.values():
            if element.__class__.__name__ in self.IGNORED_ELEMENTS:
                LOGGER.debug(
                    f"Skipping element {element} because it is in the list of elements to ignore"
                )
                continue

            spec = self.element_spec(element)
            line = spec.canonical_script(containing_object=element)
            if line is not None:
                lines.append(line)

        if model.analysis is not None:
            if model.analysis.__class__.__name__ in self.IGNORED_ACTIONS:
                LOGGER.debug(
                    f"Skipping action {model.analysis} because it is in the list of elements to "
                    f"ignore"
                )
            else:
                spec = self.action_spec(model.analysis)
                line = spec.canonical_script(containing_object=model.analysis)
                if line is not None:
                    lines.append(line)

        return lines
