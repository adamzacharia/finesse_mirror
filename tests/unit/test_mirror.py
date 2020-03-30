"""Mirror unit tests."""

from unittest import TestCase
from finesse.components import Mirror
from .mixins import SurfaceTestMixin


class MirrorTestCase(SurfaceTestMixin, TestCase):
    """Mirror unit tests."""

    COMPONENT = Mirror


if __name__ == "__main__":
    import unittest

    unittest.main()
