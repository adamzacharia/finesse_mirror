import pytest


@pytest.mark.parametrize(
    "kwargs,keyword_defaults,prefer_keywords,expected",
    (
        ## modes only
        # string
        # FIXME: these should generate modes(off) when keyword_defaults=True
        ({"modes": "off"}, False, False, ""),
        ({"modes": "off"}, False, True, ""),
        ({"modes": "off"}, True, False, ""),
        ({"modes": "off"}, True, True, ""),
        # array
        ({"modes": [[0, 1], [1, 0]]}, False, False, "modes([[0, 1], [1, 0]])"),
        ({"modes": [[0, 1], [1, 0]]}, False, True, "modes(modes=[[0, 1], [1, 0]])"),
        (
            {"modes": [[0, 1], [1, 0]]},
            True,
            False,
            "modes([[0, 1], [1, 0]], none, none, none)",
        ),
        (
            {"modes": [[0, 1], [1, 0]]},
            True,
            True,
            "modes(modes=[[0, 1], [1, 0]], maxtem=none, include=none, remove=none)",
        ),
        ## maxtem only
        ({"maxtem": 2}, False, False, "modes(2)"),
        ({"maxtem": 2}, False, True, "modes(maxtem=2)"),
        ({"maxtem": 2}, True, False, "modes(none, 2, none, none)"),
        (
            {"maxtem": 2},
            True,
            True,
            "modes(modes=none, maxtem=2, include=none, remove=none)",
        ),
        ## modes and maxtem
        # string mode, numeric maxtem
        ({"modes": "even", "maxtem": 4}, False, False, "modes(even, 4)"),
        ({"modes": "even", "maxtem": 4}, False, True, "modes(modes=even, maxtem=4)"),
        ({"modes": "even", "maxtem": 4}, True, False, "modes(even, 4, none, none)"),
        (
            {"modes": "even", "maxtem": 4},
            True,
            True,
            "modes(modes=even, maxtem=4, include=none, remove=none)",
        ),
    ),
)
def test_modes(
    model, unparse_command, kwargs, keyword_defaults, prefer_keywords, expected
):
    model.modes(**kwargs)
    script = unparse_command(
        model,
        "modes",
        keyword_defaults=keyword_defaults,
        prefer_keywords=prefer_keywords,
    )
    assert script == expected
