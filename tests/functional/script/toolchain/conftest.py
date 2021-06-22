import pytest
from finesse.model import Model
from finesse.parameter import float_parameter
from finesse.components.general import Connector
from finesse.components.node import NodeDirection, NodeType
from finesse.detectors.general import Detector
from finesse.script.adapter import (
    ItemAdapter,
    ItemFactory,
    ItemSetter,
    ItemDocumenter,
)
from finesse.script.spec import BaseSpec
from finesse.script.util import SignatureArgumentMixin


@pytest.fixture
def spec():
    """Kat spec with no registered elements, commands, etc.

    The spec is shared by builder and generator tests.
    """

    class EmptyTestSpec(BaseSpec):
        """Empty specification class, used by tests."""

    return EmptyTestSpec()


@pytest.fixture
def model():
    class FakeModel(Model):
        """A fake model."""

    return FakeModel()


@pytest.fixture
def fake_element_cls():
    @float_parameter("a", "Fake Parameter A")
    @float_parameter("b", "Fake Parameter B")
    class FakeElement(Connector):
        """A fake 2-port element."""

        def __init__(self, name, a=None, b=None):
            super().__init__(name)
            self.a = a
            self.b = b

            # Add some ports.
            self._add_port("p1", NodeType.OPTICAL)
            self.p1._add_node("i", NodeDirection.INPUT)
            self.p1._add_node("o", NodeDirection.OUTPUT)

            self._add_port("p2", NodeType.OPTICAL)
            self.p2._add_node("i", NodeDirection.INPUT)
            self.p2._add_node("o", NodeDirection.OUTPUT)

    return FakeElement


@pytest.fixture
def fake_element_factory_cls():
    class FakeElementFactory(ItemFactory):
        def __init__(self, element_type, last=False, **kwargs):
            super().__init__(**kwargs)
            self.element_type = element_type
            self.last = last

        def __call__(self, *args, **kwargs):
            return self.element_type(*args, **kwargs)

    return FakeElementFactory


@pytest.fixture
def fake_element_setter_cls():
    class FakeElementSetter(SignatureArgumentMixin, ItemSetter):
        def __init__(self, element_type, **kwargs):
            super().__init__(
                sigtype=element_type.__init__, sig_exclude=["self", "name"], **kwargs
            )

        def __call__(self, model, item):
            model.add(item)

    return FakeElementSetter


@pytest.fixture
def fake_element_documenter_cls():
    class FakeElementDocumenter(ItemDocumenter):
        def __init__(self, _, **kwargs):
            super().__init__(**kwargs)

        def docstring(self, short_names=False):
            return "__docstring__"

        def _syntax(self, item_name, unbuilder, optional_as_positional):
            return f"{item_name} name __args__"

    return FakeElementDocumenter


@pytest.fixture
def fake_element_adapter_cls():
    class FakeElementAdapter(ItemAdapter):
        pass

    return FakeElementAdapter


@pytest.fixture
def fake_element_adapter(
    fake_element_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element",
        factory=fake_element_factory_cls(fake_element_cls),
        setter=fake_element_setter_cls(fake_element_cls),
        documenter=fake_element_documenter_cls(fake_element_cls),
    )


@pytest.fixture
def fake_element_nomodelparams_cls():
    class FakeNoModelParamsElement(Connector):
        """A fake element with no model parameters.

        This is used where the behaviour of model parameters might interfere with the
        functionality under test, for example when testing eager evaluation of arrays
        (see `test_eager_numerical_array`).
        """

        def __init__(self, name, a=None, b=None):
            super().__init__(name)
            self.a = a
            self.b = b

            # Add some ports.
            self._add_port("p1", NodeType.OPTICAL)
            self.p1._add_node("i", NodeDirection.INPUT)
            self.p1._add_node("o", NodeDirection.OUTPUT)
            self._add_port("p2", NodeType.OPTICAL)
            self.p2._add_node("i", NodeDirection.INPUT)
            self.p2._add_node("o", NodeDirection.OUTPUT)

    return FakeNoModelParamsElement


@pytest.fixture
def fake_element_nomodelparams_adapter(
    fake_element_nomodelparams_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element_nomodelparams",
        factory=fake_element_factory_cls(fake_element_nomodelparams_cls),
        setter=fake_element_setter_cls(fake_element_nomodelparams_cls),
        documenter=fake_element_documenter_cls(fake_element_nomodelparams_cls),
    )


@pytest.fixture
def fake_last_element_adapter(
    fake_element_nomodelparams_cls,
    fake_element_adapter_cls,
    fake_element_factory_cls,
    fake_element_setter_cls,
    fake_element_documenter_cls,
):
    return fake_element_adapter_cls(
        "fake_element_last",
        factory=fake_element_factory_cls(fake_element_nomodelparams_cls, last=True),
        setter=fake_element_setter_cls(fake_element_nomodelparams_cls),
        documenter=fake_element_documenter_cls(fake_element_nomodelparams_cls),
    )


@pytest.fixture
def fake_element_pos_kw_only_param_cls():
    class FakePosKwOnlyParamElement(Connector):
        """A fake element with positional-only, positional-or-keyword, and keyword-only
        parameters (none of which are model parameters)."""

        def __init__(self, name, a, /, b=None, *, c=None):
            super().__init__(name)
            self.a = a
            self.b = b
            self.c = c

            # Add some ports.
            self._add_port("p1", NodeType.OPTICAL)
            self.p1._add_node("i", NodeDirection.INPUT)
            self.p1._add_node("o", NodeDirection.OUTPUT)
            self._add_port("p2", NodeType.OPTICAL)
            self.p2._add_node("i", NodeDirection.INPUT)
            self.p2._add_node("o", NodeDirection.OUTPUT)

    return FakePosKwOnlyParamElement


@pytest.fixture
def fake_binop_cls():
    class FakeBinaryOperation:
        """A fake binary operation."""

        def __init__(self, operator, lhs, rhs):
            self.operator = operator
            self.lhs = lhs
            self.rhs = rhs

        def eval(self):
            return eval(f"{self.lhs}{self.operator}{self.rhs}")

    return FakeBinaryOperation


@pytest.fixture
def fake_unop_cls():
    class FakeUnaryOperation:
        """A fake unary operation."""

        def __init__(self, operator, argument):
            self.operator = operator
            self.argument = argument

        def eval(self):
            return eval(f"{self.operator}{self.argument}")

    return FakeUnaryOperation


@pytest.fixture
def fake_detector_cls():
    class FakeDetector(Detector):
        """A fake detector element."""

        def __init__(self, name, target):
            super().__init__(name)
            self.target = target

    return FakeDetector


@pytest.fixture
def fake_analysis_cls():
    class FakeAnalysis:
        """A fake action."""

        def __init__(self, a=None, b=None):
            self.a = a
            self.b = b

    return FakeAnalysis


@pytest.fixture
def fake_analysis_factory_cls():
    class FakeAnalysisFactory(ItemFactory):
        def __init__(self, analysis_type, **kwargs):
            super().__init__(**kwargs)
            self.analysis_type = analysis_type

        def __call__(self, *args, **kwargs):
            return self.analysis_type(*args, **kwargs)

    return FakeAnalysisFactory


@pytest.fixture
def fake_analysis_setter_cls():
    class FakeAnalysisSetter(SignatureArgumentMixin, ItemSetter):
        def __init__(self, analysis_type, **kwargs):
            super().__init__(
                sigtype=analysis_type.__init__, sig_exclude=["self"], **kwargs
            )

        def __call__(self, model, item):
            model.add(item)

    return FakeAnalysisSetter


@pytest.fixture
def fake_analysis_adapter_cls():
    class FakeAnalysisAdapter(ItemAdapter):
        pass

    return FakeAnalysisAdapter


@pytest.fixture
def fake_analysis_documenter_cls():
    class FakeAnalysisDocumenter(ItemDocumenter):
        def __init__(self, _, **kwargs):
            super().__init__(**kwargs)

        def docstring(self, short_names=False):
            return "__docstring__"

        def _syntax(self, item_name, unbuilder, optional_as_positional):
            return f"{item_name}(__args__)"

    return FakeAnalysisDocumenter


@pytest.fixture
def fake_analysis_adapter(
    fake_analysis_cls,
    fake_analysis_adapter_cls,
    fake_analysis_factory_cls,
    fake_analysis_setter_cls,
    fake_analysis_documenter_cls,
):
    return fake_analysis_adapter_cls(
        "fake_analysis",
        factory=fake_analysis_factory_cls(fake_analysis_cls),
        setter=fake_analysis_setter_cls(fake_analysis_cls),
        documenter=fake_analysis_documenter_cls(fake_analysis_cls),
    )


@pytest.fixture
def fake_command_func():
    def fake_command_func(a=None, b=None):
        pass

    return fake_command_func


@pytest.fixture
def fake_command_setter_cls():
    class FakeCommandSetter(SignatureArgumentMixin, ItemSetter):
        def __init__(self, command_func, **kwargs):
            super().__init__(sigtype=command_func, **kwargs)
            self.command_func = command_func

        def __call__(self, model, argskwargs):
            args, kwargs = argskwargs
            self.command_func(*args, **kwargs)

    return FakeCommandSetter


@pytest.fixture
def fake_command_documenter_cls():
    class FakeCommandDocumenter(ItemDocumenter):
        def __init__(self, _, **kwargs):
            super().__init__(**kwargs)

        def docstring(self, short_names=False):
            return "__docstring__"

        def _syntax(self, item_name, unbuilder, optional_as_positional):
            return f"{item_name}(__args__)"

    return FakeCommandDocumenter


@pytest.fixture
def fake_command_adapter_cls():
    class FakeCommandAdapter(ItemAdapter):
        pass

    return FakeCommandAdapter


@pytest.fixture
def fake_command_adapter(
    fake_command_func,
    fake_command_adapter_cls,
    fake_command_setter_cls,
    fake_command_documenter_cls,
):
    return fake_command_adapter_cls(
        "fake_command",
        setter=fake_command_setter_cls(fake_command_func),
        documenter=fake_command_documenter_cls(fake_command_func),
    )
