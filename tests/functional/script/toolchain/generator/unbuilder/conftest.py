import pytest
from finesse.script.compiler import KatCompiler
from finesse.script.spec import ElementDumper, AnalysisDumper


@pytest.fixture
def compiler(spec):
    return KatCompiler(spec=spec)


@pytest.fixture
def element_dumper():
    def _(element_cls):
        return ElementDumper(element_cls)

    return _


@pytest.fixture
def element_dump(spec, element_dumper):
    def _(directive, element_cls, element):
        return element_dumper(element_cls)(spec.elements[directive], element)

    return _


@pytest.fixture
def analysis_dumper():
    def _(analysis_cls):
        return AnalysisDumper(analysis_cls)

    return _


@pytest.fixture
def analysis_dump(spec, analysis_dumper):
    def _(directive, analysis_cls, analysis):
        return analysis_dumper(analysis_cls)(spec.analyses[directive], analysis)

    return _
