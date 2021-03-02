"""Data for use in tests."""


SI_PREFICES = {
    # Taken from lexer NUMBER tokeniser.
    "p": -12,
    "n": -9,
    "u": -6,
    "m": -3,
    "k": 3,
    "M": 6,
    "G": 9,
    "T": 12,
}


BOOLEANS = (
    (r"false", False),
    (r"true", True),
)


STRINGS = (
    # Single quotes.
    (r"'my string'", "my string"),
    (r"' my string'", " my string"),
    (r"'  my   string  '", "  my   string  "),
    (r"'\"my string'", '"my string'),
    (r"'\"\"my \'string'", '""my \'string'),
    # Double quotes.
    (r'"my string"', "my string"),
    (r'" my string"', " my string"),
    (r'"  my   string  "', "  my   string  "),
    (r'"\"my string"', '"my string'),
    (r'"\"\"my \'string"', '""my \'string'),
)


# No signs allowed!
INTEGERS = (
    ("0.", 0),
    ("50505", 50505),
)


# No signs allowed!
FLOATS_STD = (
    ("0.0", 0),
    ("15.151", 15.151),
)
FLOATS_SCIENTIFIC = (
    ("0.e7", 0e7),
    ("0.0e7", 0e7),
    ("1.23e7", 1.23e7),
    ("1.23e+7", 1.23e7),
    ("1.23e-7", 1.23e-7),
)
FLOATS_INF = (("inf", float("inf")),)
FLOATS = (*FLOATS_STD, *FLOATS_SCIENTIFIC, *FLOATS_INF)


# No signs allowed!
IMAGINARIES = (
    ("0j", 0j),
    ("0.j", 0j),
    ("0.0j", 0j),
    ("10j", 10j),
    ("1.32j", 1.32j),
    # Scientific.
    ("0e7j", 0e7j),
    ("0.e7j", 0e7j),
    ("0.0e7j", 0e7j),
    ("1.23e7j", 1.23e7j),
    ("1.23e+7j", 1.23e7j),
    ("1.23e-7j", 1.23e-7j),
    # Infinities.
    ("infj", complex("infj")),
)
