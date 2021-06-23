import pytest
from finesse.script.compiler import KatCompiler
from finesse.script.spec import AnalysisDumper


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)


@pytest.fixture
def fake_analysis_dumper(fake_analysis_cls):
    return AnalysisDumper(fake_analysis_cls)


@pytest.fixture
def fake_analysis_dump(fake_analysis_dumper, fake_analysis_adapter, fake_analysis_cls):
    """Get function that can be passed :class:`.Action` constructor arguments to build
    an :class:`.AnalysisDump`."""

    def _(*args, **kwargs):
        return fake_analysis_dumper(
            fake_analysis_adapter, fake_analysis_cls(*args, **kwargs)
        )

    return _
