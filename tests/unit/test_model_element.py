"""Model element unit tests."""

from unittest import TestCase

if __name__ == "__main__":
    from mocks import MockModelElement
    from mixins import ModelElementTestMixin
else:
    from .mocks import MockModelElement
    from .mixins import ModelElementTestMixin


class ModelElementTestCase(ModelElementTestMixin, TestCase):
    """Model element unit tests."""

    COMPONENT = MockModelElement


if __name__ == "__main__":
    import unittest

    unittest.main()
