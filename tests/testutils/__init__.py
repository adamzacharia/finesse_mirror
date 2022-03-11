"""Shared utilities for Finesse tests."""

from finesse.script.spec import KatSpec


_SPEC = KatSpec()

# Supported KatScript operators.
BINARY_OPERATORS = _SPEC.binary_operators
UNARY_OPERATORS = _SPEC.unary_operators
CONSTANTS = _SPEC.constants
EXPRESSION_FUNCTIONS = _SPEC.expression_functions
