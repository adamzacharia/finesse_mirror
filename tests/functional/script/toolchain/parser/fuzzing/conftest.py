import math
import cmath
import pytest
from hypothesis import assume
from finesse.components.general import Connector
from finesse.script.adapter import ItemAdapter
from finesse.script.spec import KatSpec, ElementFactory, ElementSetter
from finesse.script.compiler import KatCompiler


# Some expressions produce errors that are hard to detect before evaluating, so we
# instead define some allowed failures.
ALLOWED_ERRORS = [
    # Invalid complex exponentiation.
    "complex exponentiation",
    # Invalid complex arithmetic, e.g. `1 // (1+2j)`, < Python 3.10.
    "can't take floor of complex number.",
    # Invalid complex arithmetic, e.g. `1 // (1+2j)`, Python 3.10+ (bpo-41974).
    "unsupported operand type(s) for //: 'int' and 'complex'",
    "unsupported operand type(s) for //: 'complex' and 'int'",
    "unsupported operand type(s) for //: 'float' and 'complex'",
    "unsupported operand type(s) for //: 'complex' and 'float'",
    "unsupported operand type(s) for //: 'complex' and 'complex'",
]


def python_eval_kat(value):
    """Evaluate a KatScript expression using Python."""
    value = str(value)
    value = value.replace("inf", "float('inf')")

    return eval(value)


def resolve(value):
    if isinstance(value, list):
        for index, item in enumerate(value):
            value[index] = resolve(item)
    else:
        try:
            value = value.eval()
        except AttributeError:
            pass

    return value


@pytest.fixture(scope="package")
def compare_parsed_value():
    """Special package-scoped parser for fuzzing values."""

    class FakeNoParamElement(Connector):
        """A fake element with no model parameters."""

        def __init__(self, name, a=None):
            super().__init__(name)
            self.a = a

    # Register special fuzz component.
    spec = KatSpec()
    spec.register_element(
        ItemAdapter(
            "fuzz",
            factory=ElementFactory(item_type=FakeNoParamElement),
            setter=ElementSetter(item_type=FakeNoParamElement),
        )
    )
    compiler = KatCompiler(spec=spec)

    def _compare(value, expected, exact):
        model = compiler.compile(f"fuzz fuzzer {value}")
        resolved = resolve(model.fuzzer.a)
        expected = resolve(expected)

        # Some special conditions first.
        if (
            isinstance(resolved, complex)
            and isinstance(expected, complex)
            and cmath.isnan(resolved)
            and cmath.isnan(expected)
        ):
            # Both nan.
            return
        if (
            isinstance(resolved, float)
            and isinstance(expected, float)
            and math.isnan(resolved)
            and math.isnan(expected)
        ):
            # Both nan.
            return

        if exact:
            assert resolved == expected
        else:
            assert resolved == pytest.approx(expected)

    def _(value, exact=True):
        try:
            # The str() method of Function should be Python syntax compatible.
            expected = python_eval_kat(value)
            _compare(value, expected, exact=exact)
        except ZeroDivisionError:
            # There are infinitely many zero division errors so we catch them before the
            # general catch-all exception below.
            assume(False)
        except OverflowError:
            # Nothing we can do about this.
            assume(False)
        except Exception as e:
            if str(e) in ALLOWED_ERRORS:
                assume(False)
            else:
                raise

    return _
