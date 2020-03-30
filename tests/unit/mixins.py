"""Mixins to add shared functionality to test classes."""

import abc
import numpy as np
from unittest import skip  # temporary


class BaseComponentMixin(metaclass=abc.ABCMeta):
    """Component type to test."""

    COMPONENT = None

    def instance(self, *args, **kwargs):
        """Get an instance of the component under test."""
        return self.COMPONENT(*args, **kwargs)


class ModelElementTestMixin(BaseComponentMixin, metaclass=abc.ABCMeta):
    """Model element unit tests.

    This class should not be used directly, but inherited alongside :class:`unittest.TestCase` to
    provide tests for classes inherting from :class:`~finesse.components.Surface`.
    """

    def test_name__empty_invalid(self):
        """Test that empty strings as names are invalid."""
        self.assertRaises(ValueError, self.instance, name="")

    def test_name__non_ascii_invalid(self):
        """Test that non-ASCII characters are invalid.

        Data generated with `faker <https://faker.readthedocs.io/>`__:

        >>> from faker import Faker
        >>> Faker.seed(314159)
        >>> fake = Faker()
        >>> fake.lexify('?'*10, letters=[str(chr(x)) for x in range(1000, 2000)])
        """
        self.assertRaises(ValueError, self.instance, name="ҨԆўԚԝҠؠۇҵץ")


class SurfaceTestMixin(BaseComponentMixin, metaclass=abc.ABCMeta):
    """Surface unit tests.

    This class should not be used directly, but inherited alongside :class:`unittest.TestCase` to
    provide tests for classes inherting from :class:`~finesse.components.Surface`.
    """

    def test_rtl(self):
        """Test constructor with all of R, T, L specified.

        Note: energy conservation violation is allowed here; it is handled later by
        :class:`~finesse.analysis.base.BaseAnalysis`.
        """
        component = self.instance(name="cmp", R=0.9, T=0.09, L=0.01)
        self.assertEqual(float(component.R), 0.9)
        self.assertEqual(float(component.T), 0.09)
        self.assertEqual(float(component.L), 0.01)

    @skip("May need to be moved to integration test on BaseAnaylsis - see #34")
    def test_rtl__two_from_three(self):
        """Test that the constructor correctly forces R+T+L = 1 from provided pairs of R, T, L."""
        params = dict(R=0.5, T=0.4, L=0.1)

        def _do_two_from_three_test(param):
            with self.subTest(
                msg=f"infer one of R, T, L from the other two", param=param
            ):
                # Copy the parameters and remove the one being tested.
                test_params = dict(params)
                del test_params[param]

                component = self.instance(name="cmp", **test_params)

                # Check the parameters are as they should be.
                for thisparam in params:
                    self.assertEqual(
                        float(getattr(component, thisparam)), params[thisparam]
                    )

        _do_two_from_three_test("R")
        _do_two_from_three_test("T")
        _do_two_from_three_test("L")

    @skip("May need to be moved to integration test on BaseAnaylsis - see #34")
    def test_rtl__negative_invalid(self):
        """Test that R, T and L cannot be negative."""
        # One parameter negative, all add up to 1.
        self.assertRaises(ValueError, self.instance, name="cmp", R=-1, T=0.5, L=0.5)
        self.assertRaises(ValueError, self.instance, name="cmp", R=0.5, T=-0.5, L=1)
        self.assertRaises(ValueError, self.instance, name="cmp", R=0.5, T=0.7, L=-0.2)
        # All parameters negative.
        self.assertRaises(ValueError, self.instance, name="cmp", R=-1, T=-1, L=-1)

    @skip("May need to be moved to integration test on BaseAnaylsis - see #34")
    def test_rc__zero_invalid(self):
        """Test that radius of curvature cannot be 0."""
        self.assertRaises(ValueError, self.instance, name="cmp", R=0.5, T=0.5, Rc=0)

    @skip("May need to be moved to integration test on BaseAnaylsis - see #34")
    def test_mass__negative_invalid(self):
        """Test that mass cannot be negative."""
        self.assertRaises(ValueError, self.instance, name="cmp", R=0.5, T=0.5, mass=-1)
        self.assertRaises(
            ValueError, self.instance, name="cmp", R=0.5, T=0.5, mass=-314.15
        )
        self.assertRaises(
            ValueError, self.instance, name="cmp", R=0.5, T=0.5, mass=float("-inf")
        )
        self.assertRaises(
            ValueError, self.instance, name="cmp", R=0.5, T=0.5, mass=-np.inf
        )
