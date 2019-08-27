"""AC analyses"""

import numpy as np
from ..solutions import ACSolution
from .base import BaseAnalysis


class ACAnalysis(BaseAnalysis):
    """AC analysis.

    Parameters
    ----------
    model : :class:`.Model`
        The Finesse model to run.
    frequencies : :class:`np.ndarray`
        The signal frequency vector.
    """
    def __init__(self, model, frequencies):
        super().__init__(model=model)
        self.frequencies = np.array(frequencies)

    def _run(self):
        """Runs the simulation."""
        carrier, signal = self.model.build()

        with carrier, signal:
            # Solve the carrier fields
            carrier.run()
            outputs = []
            for f in self.frequencies:
                signal.run(carrier)
                outputs.append(signal.out)

        self._solution = ACSolution(self.frequencies, outputs)
