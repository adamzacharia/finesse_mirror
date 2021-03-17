from .util import powerset_permutations, Arg, ElementTest


class TestBeamsplitter(ElementTest):
    directive = "bs"
    name = "bs1"
    params = [
        ## Just R, T, L.
        # Numbers.
        [Arg("R", "1", 1), Arg("T", "0", 0)],
        [Arg("R", "1", 1), Arg("T", "0", 0), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "none", 0)],
        [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)],
        # Symbols.
        [Arg("R", "1-&bs1.T", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)],
        [Arg("R", "0.9-&bs1.T", 0.6), Arg("T", "0.3", 0.3), Arg("L", None, 0.1)],
        [Arg("R", "1-&bs1.T-&bs1.L", 0.4), Arg("T", "0.5", 0.5), Arg("L", "0.1", 0.1)],
        [
            Arg("R", "1-&bs1.T-cos(1)", 0.4),
            Arg("T", "0.1", 0.1),
            Arg("L", None, 0.35969769413186026),
        ],
        ## Extra arguments.
        *(
            [Arg("R", "0.5", 0.5), Arg("T", "0.5", 0.5), Arg("L", "0", 0)] + list(extra)
            for extra in powerset_permutations(
                (
                    Arg("phi", "45", 45),
                    Arg("Rc", "1k", 1000),
                    Arg("xbeta", "45", 45),
                    Arg("ybeta", "90", 90),
                )
            )
        ),
    ]
