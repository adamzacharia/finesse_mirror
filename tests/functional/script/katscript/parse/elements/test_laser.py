from .util import powerset_permutations, Arg, ElementTest


class TestLaser(ElementTest):
    directive = "l"
    name = "l1"
    params = [
        [Arg("P", "1", 1)],
        [Arg("P", "1-&l1.f", 0.5), Arg("f", "0.5", 0.5)],
        *powerset_permutations(
            (Arg("P", "1", 1), Arg("f", "1M", 1e6), Arg("phase", "90", 90),)
        ),
    ]
