import pytest
from finesse.model import Model
from finesse.parameter import float_parameter
from finesse.symbols import OPERATORS, FUNCTIONS
from finesse.components.general import Connector
from finesse.components.node import NodeDirection, NodeType
from finesse.script.adapter import (
    ItemAdapter,
    ElementDumper,
    ElementFactory,
    ElementSetter,
    ElementDocumenter,
    AnalysisDumper,
    AnalysisFactory,
    AnalysisSetter,
    AnalysisDocumenter,
    CommandMethodSetter,
    CommandMethodDocumenter,
)
from finesse.script.spec import BaseSpec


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
def fake_adapter():
    return ItemAdapter


@pytest.fixture
def fake_float_parameter():
    return float_parameter


@pytest.fixture
def fake_element_cls():
    """A minimal element.

    Test modules may override this to add more arguments.
    """

    class FakeElement(Connector):
        """A fake element that test modules should override."""

        def __init__(self, name):
            super().__init__(name)

            # Add some ports (required by the parent class).
            self._add_port("p1", NodeType.OPTICAL)
            self.p1._add_node("i", NodeDirection.INPUT)
            self.p1._add_node("o", NodeDirection.OUTPUT)

            self._add_port("p2", NodeType.OPTICAL)
            self.p2._add_node("i", NodeDirection.INPUT)
            self.p2._add_node("o", NodeDirection.OUTPUT)

    return FakeElement


@pytest.fixture
def fake_command_func():
    """A minimal command.

    Test modules may override this to add more arguments.
    """

    def fake_command(model):
        pass

    return fake_command


@pytest.fixture
def fake_analysis_cls():
    """A minimal analysis.

    Test modules may override this to add more arguments.
    """

    class FakeAnalysis:
        def __init__(self):
            pass

    return FakeAnalysis


@pytest.fixture
def fake_element_adapter_factory(fake_adapter):
    def _(
        element_cls,
        full_name="fake_element",
        getter_kwargs={},
        factory_kwargs={},
        setter_kwargs={},
        documenter_kwargs={},
        **adapter_kwargs,
    ):
        return fake_adapter(
            full_name,
            getter=ElementDumper(element_cls, **getter_kwargs),
            factory=ElementFactory(element_cls, **factory_kwargs),
            setter=ElementSetter(element_cls, **setter_kwargs),
            documenter=ElementDocumenter(element_cls, **documenter_kwargs),
            **adapter_kwargs,
        )

    return _


@pytest.fixture
def fake_analysis_adapter_factory(fake_adapter):
    def _(
        analysis_cls,
        full_name="fake_analysis",
        getter_kwargs={},
        factory_kwargs={},
        setter_kwargs={},
        documenter_kwargs={},
        **adapter_kwargs,
    ):
        return fake_adapter(
            full_name,
            getter=AnalysisDumper(analysis_cls, **getter_kwargs),
            factory=AnalysisFactory(analysis_cls, **factory_kwargs),
            setter=AnalysisSetter(analysis_cls, **setter_kwargs),
            documenter=AnalysisDocumenter(analysis_cls, **documenter_kwargs),
            **adapter_kwargs,
        )

    return _


@pytest.fixture
def fake_command_adapter_factory(fake_adapter):
    # Assume the passed `command_func` is a function, not method, so we exclude the
    # first argument `model` by default.
    def _(
        command_func,
        full_name="fake_command",
        sig_exclude=("model",),
        getter_kwargs={},
        setter_kwargs={},
        documenter_kwargs={},
        **adapter_kwargs,
    ):
        return fake_adapter(
            full_name,
            # No getter because commands don't typically follow the same pattern.
            setter=CommandMethodSetter(
                command_func, sig_exclude=sig_exclude, **setter_kwargs
            ),
            documenter=CommandMethodDocumenter(
                command_func, sig_exclude=sig_exclude, **documenter_kwargs
            ),
            **adapter_kwargs,
        )

    return _


# @pytest.fixture
# def fake_element_nomodelparams_cls():
#     class FakeNoModelParamsElement(Connector):
#         """A fake element with no model parameters.

#         This is used where the behaviour of model parameters might interfere with the
#         functionality under test, for example when testing eager evaluation of arrays
#         (see `test_eager_numerical_array`).
#         """

#         def __init__(self, name, a=None, b=None):
#             super().__init__(name)
#             self.a = a
#             self.b = b

#             # Add some ports.
#             self._add_port("p1", NodeType.OPTICAL)
#             self.p1._add_node("i", NodeDirection.INPUT)
#             self.p1._add_node("o", NodeDirection.OUTPUT)
#             self._add_port("p2", NodeType.OPTICAL)
#             self.p2._add_node("i", NodeDirection.INPUT)
#             self.p2._add_node("o", NodeDirection.OUTPUT)

#     return FakeNoModelParamsElement


# @pytest.fixture
# def fake_element_nomodelparams_adapter(
#     fake_element_nomodelparams_cls,
#     fake_element_adapter_cls,
#     fake_element_factory_cls,
#     fake_element_setter_cls,
#     fake_element_documenter_cls,
# ):
#     return fake_element_adapter_cls(
#         "fake_element_nomodelparams",
#         factory=fake_element_factory_cls(fake_element_nomodelparams_cls),
#         setter=fake_element_setter_cls(fake_element_nomodelparams_cls),
#         documenter=fake_element_documenter_cls(fake_element_nomodelparams_cls),
#     )


# @pytest.fixture
# def fake_last_element_adapter(
#     fake_element_nomodelparams_cls,
#     fake_element_adapter_cls,
#     fake_element_factory_cls,
#     fake_element_setter_cls,
#     fake_element_documenter_cls,
# ):
#     return fake_element_adapter_cls(
#         "fake_element_last",
#         factory=fake_element_factory_cls(fake_element_nomodelparams_cls, last=True),
#         setter=fake_element_setter_cls(fake_element_nomodelparams_cls),
#         documenter=fake_element_documenter_cls(fake_element_nomodelparams_cls),
#     )


# @pytest.fixture
# def fake_element_pos_kw_only_param_cls():
#     class FakePosKwOnlyParamElement(Connector):
#         """A fake element with positional-only, positional-or-keyword, and keyword-only
#         parameters (none of which are model parameters)."""

#         def __init__(self, name, a, /, b=None, *, c=None):
#             super().__init__(name)
#             self.a = a
#             self.b = b
#             self.c = c

#             # Add some ports.
#             self._add_port("p1", NodeType.OPTICAL)
#             self.p1._add_node("i", NodeDirection.INPUT)
#             self.p1._add_node("o", NodeDirection.OUTPUT)
#             self._add_port("p2", NodeType.OPTICAL)
#             self.p2._add_node("i", NodeDirection.INPUT)
#             self.p2._add_node("o", NodeDirection.OUTPUT)

#     return FakePosKwOnlyParamElement


@pytest.fixture
def fake_noop():
    """A fake operation that should not be called. If called, it triggers an error.

    This is useful for use in tests where the operator is not expected to be called.
    """

    def noop():
        raise RuntimeError(
            "This should not have been called, and indicates a test error. "
            "Make or use a Finesse operation if the results of this function are to be "
            "read."
        )

    return noop


@pytest.fixture
def finesse_binop_add():
    return OPERATORS["__add__"]


@pytest.fixture
def finesse_binop_sub():
    return OPERATORS["__sub__"]


@pytest.fixture
def finesse_binop_mul():
    return OPERATORS["__mul__"]


@pytest.fixture
def finesse_unop_neg():
    return FUNCTIONS["neg"]


# @pytest.fixture
# def fake_detector_cls():
#     class FakeDetector(Detector):
#         """A fake detector element."""

#         def __init__(self, name, target):
#             super().__init__(name)
#             self.target = target

#     return FakeDetector
