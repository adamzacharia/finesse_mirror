"""AC solution."""

import numpy as np
from .base import BaseSolution


class ACSolution(BaseSolution):
    def __init__(self, frequencies, outputs):
        self.frequencies = frequencies
        self.outputs = outputs
