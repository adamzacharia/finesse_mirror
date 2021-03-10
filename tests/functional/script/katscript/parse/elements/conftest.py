def pytest_generate_tests(metafunc):
    """Generate test inputs for elements.

    This is called once per each test function to generate test inputs.
    """

    directive = metafunc.cls.directive
    name = metafunc.cls.name
    params = metafunc.cls.params
    assert directive, "Test class needs a 'directive' attribute"
    assert name, "Test class needs a 'name' attribute"
    assert params, "Test class needs an 'params' attribute"

    newparams = []
    for args in params:
        newargs = []
        newkwargs = {}
        expected = {}
        for arg in args:
            if arg.value is not None:
                newargs.append(arg.value)
            if arg.expected is not None:
                expected[arg.param] = arg.expected
        newparams.append((directive, name, newargs, newkwargs, expected))

    metafunc.parametrize("directive,name,args,kwargs,expected", newparams)
