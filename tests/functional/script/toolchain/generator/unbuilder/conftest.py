import pytest
from finesse.script.compiler import KatCompiler
from finesse.script.spec import ElementDumper, AnalysisDumper


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)


@pytest.fixture
def fake_element_dumper(fake_element_cls):
    return ElementDumper(fake_element_cls)


@pytest.fixture
def existing_fake_element_dump(spec, fake_element_dumper):
    def _(directive, element):
        return fake_element_dumper(spec.elements[directive], element)

    return _


@pytest.fixture
def fake_element_dump(existing_fake_element_dump, fake_element_cls):
    """Get function that can be passed :class:`.ModelElement` constructor arguments to
    build an :class:`.ElementDump`."""

    def _(directive, *args, **kwargs):
        return existing_fake_element_dump(directive, fake_element_cls(*args, **kwargs))

    return _


@pytest.fixture
def fake_analysis_dumper(fake_analysis_cls):
    return AnalysisDumper(fake_analysis_cls)


@pytest.fixture
def fake_analysis_dump(spec, fake_analysis_dumper, fake_analysis_cls):
    """Get function that can be passed :class:`.Action` constructor arguments to build
    an :class:`.AnalysisDump`."""

    def _(directive, *args, **kwargs):
        return fake_analysis_dumper(
            spec.analyses[directive], fake_analysis_cls(*args, **kwargs)
        )

    return _
