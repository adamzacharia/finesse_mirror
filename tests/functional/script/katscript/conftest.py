import pytest
from finesse.script.spec import KatSpec, ElementDumper

# The fixtures below have package scope because the tests in this directory should not
# try to modify the spec or compiler in any way. Tests that modify the spec or compiler
# should go elsewhere.


@pytest.fixture(scope="package")
def spec():
    return KatSpec()


@pytest.fixture(scope="package")
def element_dumper_factory():
    def _(element_type):
        return ElementDumper(element_type)

    return _


@pytest.fixture(scope="package")
def element_dumper(spec, element_dumper_factory):
    def _(directive, element_type, element):
        adapter = spec.elements[directive]
        element_dumper = element_dumper_factory(element_type)
        return element_dumper(adapter, element)

    return _
