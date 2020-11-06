"""CLI run command tests."""

from finesse.__main__ import run
from finesse.script import parse_file


SCRIPT = """
    laser l0 P=1
    space s1 l0.p1 itm.p1
    mirror itm R=0.99 T=0.01 Rc=-0.6
    space scav itm.p2 etm.p1 L=1
    mirror etm R=&itm.R T=&itm.T phi=&itm.phi Rc=0.6
    cav cav1 itm.p2.o
    pd pdcav itm.p1.o
    """


def test_run_same_as_python_api(cli):
    """Test that running kat script via CLI same as calling :meth:`finesse.script.parse_file`."""
    with cli.isolated_filesystem():
        with open("script.kat", "w") as fobj:
            fobj.write(SCRIPT)

        cli_result = cli.invoke(run, ["script.kat", "--no-plot"])

        api_model = parse_file("script.kat")
        api_solution = api_model.run()

    # Get rid of indents.
    cli_solution_txt = "\n".join(
        [line.strip() for line in cli_result.output.splitlines()]
    )
    assert str(api_solution) in cli_solution_txt
