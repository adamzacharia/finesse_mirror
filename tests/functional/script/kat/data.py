from finesse import Model
from finesse.symbols import OPERATORS, FUNCTIONS, CONSTANTS
from finesse.script.spec import KatSpec

_MODEL = Model()
_SPEC = KatSpec()

# Some macros.
_ADD = OPERATORS["__add__"]
_SUB = OPERATORS["__sub__"]
_MUL = OPERATORS["__mul__"]
_DIV = OPERATORS["__truediv__"]
_FLOORDIV = OPERATORS["__floordiv__"]
_POW = OPERATORS["__pow__"]
_POS = FUNCTIONS["pos"]
_NEG = FUNCTIONS["neg"]
_ABS = FUNCTIONS["abs"]
_COS = FUNCTIONS["cos"]
_SIN = FUNCTIONS["sin"]
_TAN = FUNCTIONS["tan"]
_ATAN2 = FUNCTIONS["arctan2"]
_SQRT = FUNCTIONS["sqrt"]
_PI = CONSTANTS["pi"]

# Names that cannot be used for elements.
RESERVED_NAMES = {*dir(_MODEL), *_SPEC.reserved_names}


UNARY_INTEGERS = (
    ("+0", _POS(0)),
    ("-0", _NEG(0)),
    ("+15", _POS(15)),
    ("-15", _NEG(15)),
    ("+50505", _POS(50505)),
    ("-50505", _NEG(50505)),
)


UNARY_FLOATS = (
    ("+0.", _POS(0)),
    ("-0.", _NEG(0)),
    ("+0.0", _POS(0)),
    ("-0.0", _NEG(0)),
    ("+50505.0112", _POS(50505.0112)),
    ("-50505.0112", _NEG(50505.0112)),
    # Scientific.
    ("+0.e7", _POS(0e7)),
    ("+0.0e7", _POS(0e7)),
    ("-0.e7", _NEG(0e7)),
    ("-0.0e7", _NEG(0e7)),
    ("+1.23e7", _POS(1.23e7)),
    ("+1.23e+7", _POS(1.23e7)),
    ("+1.23e-7", _POS(1.23e-7)),
    ("-1.23e7", _NEG(1.23e7)),
    ("-1.23e+7", _NEG(1.23e7)),
    ("-1.23e-7", _NEG(1.23e-7)),
    # Infinities.
    ("+inf", _POS(float("inf"))),
    ("-inf", _NEG(float("inf"))),
)


UNARY_IMAGINARIES = (
    ("+0j", _POS(0j)),
    ("+0.j", _POS(0j)),
    ("+0.0j", _POS(0j)),
    ("-0j", _NEG(0j)),
    ("-0.j", _NEG(0j)),
    ("-0.0j", _NEG(0j)),
    ("+1.32j", _POS(1.32j)),
    ("-1.32j", _NEG(1.32j)),
    # Scientific.
    ("+0e7j", _POS(0e7j)),
    ("+0.e7j", _POS(0e7j)),
    ("+0.0e7j", _POS(0e7j)),
    ("-0e7j", _NEG(0e7j)),
    ("-0.e7j", _NEG(0e7j)),
    ("-0.0e7j", _NEG(0e7j)),
    ("+1.23e7j", _POS(1.23e7j)),
    ("+1.23e+7j", _POS(1.23e7j)),
    ("+1.23e-7j", _POS(1.23e-7j)),
    ("-1.23e7j", _NEG(1.23e7j)),
    ("-1.23e+7j", _NEG(1.23e7j)),
    ("-1.23e-7j", _NEG(1.23e-7j)),
    # Infinities.
    ("+infj", _POS(complex("infj"))),
    ("-infj", _NEG(complex("infj"))),
)


# These are technically parsed in the form `FUNC(UOP, REAL) OP IMAG`.
UNARY_COMPLEX = (
    ("+0+0j", _ADD(_POS(0), 0j)),
    ("+0-0j", _SUB(_POS(0), 0j)),
    ("+0+1.23j", _ADD(_POS(0), 1.23j)),
    ("+0-1.23j", _SUB(_POS(0), 1.23j)),
    ("+0.+0j", _ADD(_POS(0), 0j)),
    ("+0.-0j", _SUB(_POS(0), 0j)),
    ("+0.+1.23j", _ADD(_POS(0), 1.23j)),
    ("+0.-1.23j", _SUB(_POS(0), 1.23j)),
    ("+0.0+0j", _ADD(_POS(0), 0j)),
    ("+0.0-0j", _SUB(_POS(0), 0j)),
    ("+0.0+1.23j", _ADD(_POS(0), 1.23j)),
    ("+0.0-1.23j", _SUB(_POS(0), 1.23j)),
    ("-0+0j", _ADD(_NEG(0), 0j)),
    ("-0-0j", _SUB(_NEG(0), 0j)),
    ("-0+1.23j", _ADD(_NEG(0), 1.23j)),
    ("-0-1.23j", _SUB(_NEG(0), 1.23j)),
    ("-0.+0j", _ADD(_NEG(0), 0j)),
    ("-0.-0j", _SUB(_NEG(0), 0j)),
    ("-0.+1.23j", _ADD(_NEG(0), 1.23j)),
    ("-0.-1.23j", _SUB(_NEG(0), 1.23j)),
    ("-0.0+0j", _ADD(_NEG(0), 0j)),
    ("-0.0-0j", _SUB(_NEG(0), 0j)),
    ("-0.0+1.23j", _ADD(_NEG(0), 1.23j)),
    ("-0.0-1.23j", _SUB(_NEG(0), 1.23j)),
    ("+1.23+10j", _ADD(_POS(1.23), 10j)),
    ("+1.23-10j", _SUB(_POS(1.23), 10j)),
    ("+1.23+1.23j", _ADD(_POS(1.23), 1.23j)),
    ("+1.23-1.23j", _SUB(_POS(1.23), 1.23j)),
    ("-1.23+10j", _ADD(_NEG(1.23), 10j)),
    ("-1.23-10j", _SUB(_NEG(1.23), 10j)),
    ("-1.23+1.23j", _ADD(_NEG(1.23), 1.23j)),
    ("-1.23-1.23j", _SUB(_NEG(1.23), 1.23j)),
    # Scientific.
    ("+1.23e7+10j", _ADD(_POS(1.23e7), 10j)),
    ("+1.23e+7+10j", _ADD(_POS(1.23e7), 10j)),
    ("+1.23e-7+10j", _ADD(_POS(1.23e-7), 10j)),
    ("+1.23e7-10j", _SUB(_POS(1.23e7), 10j)),
    ("+1.23e+7-10j", _SUB(_POS(1.23e7), 10j)),
    ("+1.23e-7-10j", _SUB(_POS(1.23e-7), 10j)),
    ("+1.23e7+1.23j", _ADD(_POS(1.23e7), 1.23j)),
    ("+1.23e+7+1.23j", _ADD(_POS(1.23e7), 1.23j)),
    ("+1.23e-7+1.23j", _ADD(_POS(1.23e-7), 1.23j)),
    ("+1.23e7-1.23j", _SUB(_POS(1.23e7), 1.23j)),
    ("+1.23e+7-1.23j", _SUB(_POS(1.23e7), 1.23j)),
    ("+1.23e-7-1.23j", _SUB(_POS(1.23e-7), 1.23j)),
    ("-1.23e7+10j", _ADD(_NEG(1.23e7), 10j)),
    ("-1.23e+7+10j", _ADD(_NEG(1.23e7), 10j)),
    ("-1.23e-7+10j", _ADD(_NEG(1.23e-7), 10j)),
    ("-1.23e7-10j", _SUB(_NEG(1.23e7), 10j)),
    ("-1.23e+7-10j", _SUB(_NEG(1.23e7), 10j)),
    ("-1.23e-7-10j", _SUB(_NEG(1.23e-7), 10j)),
    ("-1.23e7+1.23j", _ADD(_NEG(1.23e7), 1.23j)),
    ("-1.23e+7+1.23j", _ADD(_NEG(1.23e7), 1.23j)),
    ("-1.23e-7+1.23j", _ADD(_NEG(1.23e-7), 1.23j)),
    ("-1.23e7-1.23j", _SUB(_NEG(1.23e7), 1.23j)),
    ("-1.23e+7-1.23j", _SUB(_NEG(1.23e7), 1.23j)),
    ("-1.23e-7-1.23j", _SUB(_NEG(1.23e-7), 1.23j)),
    # Infinities.
    ("+1.23+infj", _ADD(_POS(1.23), complex("infj"))),
    ("+1.23-infj", _SUB(_POS(1.23), complex("infj"))),
    ("-1.23+infj", _ADD(_NEG(1.23), complex("infj"))),
    ("-1.23-infj", _SUB(_NEG(1.23), complex("infj"))),
    ("+inf+infj", _ADD(_POS(float("inf")), complex("infj"))),
    ("+inf-infj", _SUB(_POS(float("inf")), complex("infj"))),
    ("-inf+infj", _ADD(_NEG(float("inf")), complex("infj"))),
    ("-inf-infj", _SUB(_NEG(float("inf")), complex("infj"))),
    # Infinities with scientific.
    ("+1.23e7+infj", _ADD(_POS(1.23e7), complex("infj"))),
    ("+1.23e7-infj", _SUB(_POS(1.23e7), complex("infj"))),
    ("+1.23e+7+infj", _ADD(_POS(1.23e7), complex("infj"))),
    ("+1.23e+7-infj", _SUB(_POS(1.23e7), complex("infj"))),
    ("+1.23e-7+infj", _ADD(_POS(1.23e-7), complex("infj"))),
    ("+1.23e-7-infj", _SUB(_POS(1.23e-7), complex("infj"))),
    ("-1.23e7+infj", _ADD(_NEG(1.23e7), complex("infj"))),
    ("-1.23e7-infj", _SUB(_NEG(1.23e7), complex("infj"))),
    ("-1.23e+7+infj", _ADD(_NEG(1.23e7), complex("infj"))),
    ("-1.23e+7-infj", _SUB(_NEG(1.23e7), complex("infj"))),
    ("-1.23e-7+infj", _ADD(_NEG(1.23e-7), complex("infj"))),
    ("-1.23e-7-infj", _SUB(_NEG(1.23e-7), complex("infj"))),
    ("+inf+1.23e7j", _ADD(_POS(float("inf")), 1.23e7j)),
    ("+inf-1.23e7j", _SUB(_POS(float("inf")), 1.23e7j)),
    ("+inf+1.23e+7j", _ADD(_POS(float("inf")), 1.23e7j)),
    ("+inf-1.23e+7j", _SUB(_POS(float("inf")), 1.23e7j)),
    ("+inf+1.23e-7j", _ADD(_POS(float("inf")), 1.23e-7j)),
    ("+inf-1.23e-7j", _SUB(_POS(float("inf")), 1.23e-7j)),
    ("-inf+1.23e7j", _ADD(_NEG(float("inf")), 1.23e7j)),
    ("-inf-1.23e7j", _SUB(_NEG(float("inf")), 1.23e7j)),
    ("-inf+1.23e+7j", _ADD(_NEG(float("inf")), 1.23e7j)),
    ("-inf-1.23e+7j", _SUB(_NEG(float("inf")), 1.23e7j)),
    ("-inf+1.23e-7j", _ADD(_NEG(float("inf")), 1.23e-7j)),
    ("-inf-1.23e-7j", _SUB(_NEG(float("inf")), 1.23e-7j)),
)


NUMBER_EXPRESSIONS = (
    ("2+3", _ADD(2, 3)),
    ("2-3", _SUB(2, 3)),
    ("2*3", _MUL(2, 3)),
    ("2/3", _DIV(2, 3)),
    ("2//3", _FLOORDIV(2, 3)),
    ("2**3", _POW(2, 3)),
    ("2+3*4", _ADD(2, _MUL(3, 4))),
    ("3*4+2", _ADD(_MUL(3, 4), 2)),
    ("3+5**2", _ADD(3, _POW(5, 2))),
    ("3*5**2", _MUL(3, _POW(5, 2))),
    ("sqrt(1+3)+5", _ADD(_SQRT(_ADD(1, 3)), 5)),
    ("4**3**2", _POW(4, _POW(3, 2))),
    ("10/5/2", _DIV(_DIV(10, 5), 2)),
)


COMPLEX_NUMBER_EXPRESSIONS = (
    ("0+0j", _ADD(0, 0j)),
    ("0-0j", _SUB(0, 0j)),
    ("0+1.23j", _ADD(0, 1.23j)),
    ("0-1.23j", _SUB(0, 1.23j)),
    ("0.+0j", _ADD(0, 0j)),
    ("0.-0j", _SUB(0, 0j)),
    ("0.+1.23j", _ADD(0, 1.23j)),
    ("0.-1.23j", _SUB(0, 1.23j)),
    ("0.0+0j", _ADD(0, 0j)),
    ("0.0-0j", _SUB(0, 0j)),
    ("0.0+1.23j", _ADD(0, 1.23j)),
    ("0.0-1.23j", _SUB(0, 1.23j)),
    ("1.23+10j", _ADD(1.23, 10j)),
    ("1.23-10j", _SUB(1.23, 10j)),
    ("1.23+1.23j", _ADD(1.23, 1.23j)),
    ("1.23-1.23j", _SUB(1.23, 1.23j)),
    # Scientific.
    ("1.23e7+10j", _ADD(1.23e7, 10j)),
    ("1.23e+7+10j", _ADD(1.23e7, 10j)),
    ("1.23e-7+10j", _ADD(1.23e-7, 10j)),
    ("1.23e7-10j", _SUB(1.23e7, 10j)),
    ("1.23e+7-10j", _SUB(1.23e7, 10j)),
    ("1.23e-7-10j", _SUB(1.23e-7, 10j)),
    ("1.23e7+1.23j", _ADD(1.23e7, 1.23j)),
    ("1.23e+7+1.23j", _ADD(1.23e7, 1.23j)),
    ("1.23e-7+1.23j", _ADD(1.23e-7, 1.23j)),
    ("1.23e7-1.23j", _SUB(1.23e7, 1.23j)),
    ("1.23e+7-1.23j", _SUB(1.23e7, 1.23j)),
    ("1.23e-7-1.23j", _SUB(1.23e-7, 1.23j)),
    # Infinities.
    ("1.23+infj", _ADD(1.23, complex("infj"))),
    ("1.23-infj", _SUB(1.23, complex("infj"))),
    ("inf+infj", _ADD(float("inf"), complex("infj"))),
    ("inf-infj", _SUB(float("inf"), complex("infj"))),
    # Infinities with scientific.
    ("1.23e7+infj", _ADD(1.23e7, complex("infj"))),
    ("1.23e7-infj", _SUB(1.23e7, complex("infj"))),
    ("1.23e+7+infj", _ADD(1.23e7, complex("infj"))),
    ("1.23e+7-infj", _SUB(1.23e7, complex("infj"))),
    ("1.23e-7+infj", _ADD(1.23e-7, complex("infj"))),
    ("1.23e-7-infj", _SUB(1.23e-7, complex("infj"))),
    ("inf+1.23e7j", _ADD(float("inf"), 1.23e7j)),
    ("inf-1.23e7j", _SUB(float("inf"), 1.23e7j)),
    ("inf+1.23e+7j", _ADD(float("inf"), 1.23e7j)),
    ("inf-1.23e+7j", _SUB(float("inf"), 1.23e7j)),
    ("inf+1.23e-7j", _ADD(float("inf"), 1.23e-7j)),
    ("inf-1.23e-7j", _SUB(float("inf"), 1.23e-7j)),
)


FUNCTION_EXPRESSIONS = (
    ("cos(3.141)", _COS(3.141)),
    ("3.141*sin(3.141)", 3.141 * _SIN(3.141)),
    ("-3.141*tan(3.141)", _NEG(3.141) * _TAN(3.141)),
    ("-10*abs(1.82)*pos(3.141)", _NEG(10) * _ABS(1.82) * _POS(3.141),),
    ("arctan2(1, 0)", _ATAN2(1, 0)),
)


PARENTHESISED_EXPRESSIONS = (
    ("(3*5)**2", _POW(_MUL(3, 5), 2)),
    ("(2+3)*4", _MUL(_ADD(2, 3), 4)),
    ("(4**3)**2", _POW(_POW(4, 3), 2)),
    ("10/(5/2)", _DIV(10, _DIV(5, 2))),
    ("(cos(pi)+(10//4)-3)*5", _MUL(_SUB(_ADD(_COS(_PI), _FLOORDIV(10, 4)), 3), 5)),
    # With whitespace.
    ("(1 + 1)", _ADD(1, 1)),
    ("((1 + 1))", _ADD(1, 1)),
    ("(((1 + 1)))", _ADD(1, 1)),
    ("(1+ 1)", _ADD(1, 1)),
    ("(1 +1)", _ADD(1, 1)),
    ("( 1 + 1)", _ADD(1, 1)),
    ("(1 + 1 )", _ADD(1, 1)),
    ("( 1 + 1 )", _ADD(1, 1)),
    ("(1   +  1 )", _ADD(1, 1)),
    ("( 1   +  1)", _ADD(1, 1)),
    ("(  (1 + (2 - 3) ) * 5)", _MUL(_ADD(1, _SUB(2, 3)), 5)),
    (
        "((( cos(  pi ) + (10//4) - 3) ) * 5)",
        _MUL(_SUB(_ADD(_COS(_PI), _FLOORDIV(10, 4)), 3), 5),
    ),
)
