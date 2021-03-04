from .util import Arg, ElementTest


class TestMirror(ElementTest):
    directive = "m"
    name = "m1"
    params = [
        # Numbers.
        [Arg("R", "1", 1), Arg("T", "0", 0)],
        [Arg("R", "1", 1), Arg("T", "0", 0), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)],
        # Symbols.
        [Arg("R", "1-&m1.T", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)],
        [Arg("R", "0.9-&m1.T", 0.6), Arg("T", "0.3", 0.3), Arg("L", None, 0.1)],
        [Arg("R", "1-&m1.T-&m1.L", 0.4), Arg("T", "0.5", 0.5), Arg("L", "0.1", 0.1)],
        [
            Arg("R", "1-&m1.T-cos(1)", 0.4),
            Arg("T", "0.1", 0.1),
            Arg("L", None, 0.35969769413186026),
        ],
    ]
