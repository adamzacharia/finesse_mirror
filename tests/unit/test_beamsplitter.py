"""Beamsplitter unit tests."""

from unittest import TestCase
from finesse.components import Beamsplitter

if __name__ == "__main__":
    from mixins import SurfaceTestMixin
else:
    from .mixins import SurfaceTestMixin


class BeamsplitterTestCase(SurfaceTestMixin, TestCase):
    """Beamsplitter unit tests."""

    COMPONENT = Beamsplitter


if __name__ == "__main__":
    import unittest

    unittest.main()
