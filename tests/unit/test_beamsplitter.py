"""Beamsplitter unit tests."""

from unittest import TestCase
from finesse.components import Beamsplitter
from .mixins import SurfaceTestMixin


class BeamsplitterTestCase(SurfaceTestMixin, TestCase):
    """Beamsplitter unit tests."""

    COMPONENT = Beamsplitter


if __name__ == "__main__":
    import unittest

    unittest.main()
