import finesse
import pytest
import numpy as np


def test_nested_array_solutions():
    model = finesse.script.parse(
        """
                                    l l1
                                    pd P l1.p1.o
                                    """
    )

    sol = model.run("xaxis(l1.P, lin, 0, 1, 10, post_step=noxaxis())")

    assert np.allclose(sol["P"], sol.x[0]), "Didn't return pd P result"
    assert len(sol["post_step"].children) == 11, "Didn't return 11 post_step values"
    assert isinstance(
        sol["post_step"].children[0], finesse.solutions.ArraySolution
    ), "Didn't return ArraySolution"


def test_selection():
    model = finesse.script.parse(
        """
        l l1
        pd P l1.p1.o
        pd A l1.p1.o
        """
    )

    sol = model.run('noxaxis(name="A")')
    assert isinstance(sol["A"], float), "Didn't return pd A result"

    model = finesse.script.parse(
        """
        l l1
        pd P l1.p1.o
        """
    )

    sol = model.run('noxaxis(name="A")')
    assert isinstance(
        sol["A"], finesse.solutions.ArraySolution
    ), "Didn't return A solution"
    assert isinstance(
        sol[["A"]], finesse.solutions.ArraySolution
    ), "Didn't return A solution using a list of names"

    model = finesse.script.parse(
        """
        l l1
        pd P l1.p1.o
        pd A l1.p1.o
        """
    )

    sol = model.run('series(noxaxis(name="A"), noxaxis(name="B"))')
    assert isinstance(
        sol["A"], finesse.solutions.ArraySolution
    ), "Didn't return A solution"


@pytest.mark.parametrize("N", [1, 10])
def test_array_solution_entries_limit_single_value_detector(N):
    """ArraySolution should only return the number of updates that it was asked todo,
    rather than returning a full array that was allocated in memory."""
    import finesse.analysis.actions as fa
    from finesse.solutions import ArraySolution

    model = finesse.script.parse(
        """
        l l1
        pd P l1.p1.o
        """
    )

    def test(state, name):
        sol = ArraySolution(name, None, (2 * N,), (), ())
        sol.enable_update(state.sim.detector_workspaces)
        for i in range(N):
            sol.update(i, False)
        return sol

    sol = model.run(fa.Execute(test))
    assert sol.entries == N
    assert sol["P"].shape == (N,)
    assert np.allclose(sol["P"], model.l1.P.value)


@pytest.mark.parametrize("N", [1, 10])
def test_array_solution_entries_limit_array_value_detector(N):
    """Same as above, but for detectors that return an array."""
    import finesse.analysis.actions as fa
    from finesse.solutions import ArraySolution

    model = finesse.script.parse(
        """
        l l1
        fd E l1.p1.o f=0
        modes(maxtem=3)
        gauss gbeam l1.p1.o z=0 zr=1
        """
    )

    def test(state, name):
        sol = ArraySolution(name, None, (20,), (), ())
        sol.enable_update(state.sim.detector_workspaces)
        for i in range(N):
            sol.update(i, False)
        return sol

    sol = model.run(fa.Execute(test))
    assert sol.entries == N
    assert sol["E"].shape == (N, model.homs.shape[0])


def test_array_solution_limit_entries_noxaxis():
    """Same as above, but ensure that we don't accidently limit array outputs in a
    single step array solution."""
    import finesse.analysis.actions as fa

    model = finesse.script.parse(
        """
        l l1
        fd E l1.p1.o f=0
        modes(maxtem=3)
        gauss gbeam l1.p1.o z=0 zr=1
        """
    )

    sol = model.run(fa.Noxaxis())

    assert sol["E"].shape == (model.homs.shape[0],)
