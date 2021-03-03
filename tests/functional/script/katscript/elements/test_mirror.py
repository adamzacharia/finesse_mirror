from .util import Arg, ElementTest


class TestMirror(ElementTest):
    directive = "m"
    name = "m1"
    params = [
        [Arg("R", "1", 1), Arg("T", "0", 0)],
        [Arg("R", "1", 1), Arg("T", "0", 0), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)],
    ]
