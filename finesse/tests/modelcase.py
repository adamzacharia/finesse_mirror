"""Defines a resettable model test case for convenience."""

from unittest import TestCase
from finesse import Model

class ModelTestCase(TestCase):
    """Resettable test case for model linked tests."""
    def setUp(self):
        self.reset()

    def reset(self):
        """Reset model."""
        self.model = Model()
