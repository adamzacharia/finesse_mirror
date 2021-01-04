import pytest
from finesse import Model
import finesse.components as components


@pytest.fixture
def michelson_model():
    model = Model()
    model.parse(
        """
    l L0 P=1
    s s0 L0.p1 BS.p1 L=10

    bs BS

    s sY BS.p2 ITMY.p1 L=100

    m ITMY R=0.99 T=0.01 Rc=-5580
    s LY ITMY.p2 ETMY.p1 L=10k
    m ETMY R=0.99 T=0.01 Rc=5580

    s sX BS.p3 ITMX.p1 L=100

    m ITMX R=0.99 T=0.01 Rc=-5580
    s LX ITMX.p2 ETMX.p1 L=10k
    m ETMX R=0.99 T=0.01 Rc=5580
    """
    )
    return model


def test_implicit_arm_cavity_ordering__1(michelson_model):
    """Test that cavXARM comes before cavYARM via alphabetic ordering."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2)
    michelson_model.add(FPX)
    michelson_model.add(FPY)

    assert michelson_model.trace_order == [FPX, FPY]


def test_implicit_arm_cavity_ordering__2(michelson_model):
    """Test that adding cavYARM cavity before cavXARM makes no difference to order."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2)
    michelson_model.add(FPY)
    michelson_model.add(FPX)

    assert michelson_model.trace_order == [FPX, FPY]


def test_explicit_arm_cavity_ordering__x_priority(michelson_model):
    """Test that giving cavXARM priority arg puts it first."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2, priority=1)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2)
    michelson_model.add(FPX)
    michelson_model.add(FPY)

    assert michelson_model.trace_order == [FPX, FPY]


def test_explicit_arm_cavity_ordering__y_priority(michelson_model):
    """Test that giving cavYARM priority arg puts it first."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2, priority=1)
    michelson_model.add(FPX)
    michelson_model.add(FPY)

    assert michelson_model.trace_order == [FPY, FPX]


def test_explicit_arm_cavity_ordering__xy_priority(michelson_model):
    """Test that giving cavXARM and cavYARM priority args with X having higher
    priority puts it first."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2, priority=2)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2, priority=1)
    michelson_model.add(FPX)
    michelson_model.add(FPY)

    assert michelson_model.trace_order == [FPX, FPY]


def test_explicit_arm_cavity_ordering__xy_equal_priority(michelson_model):
    """Test that giving cavXARM and cavYARM equal priority args puts X first."""
    FPX = components.Cavity("cavXARM", michelson_model.ITMX.p2, priority=1)
    FPY = components.Cavity("cavYARM", michelson_model.ITMY.p2, priority=1)
    michelson_model.add(FPY)
    michelson_model.add(FPX)

    assert michelson_model.trace_order == [FPX, FPY]


# TODO (sjr) More edge case tests with many dependencies --- including Gauss objects
