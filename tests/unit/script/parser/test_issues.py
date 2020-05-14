"""Kat file parser issue detection unit tests."""

import logging


def test_warning_is_triggered_when_user_specifies_maxtem_and_modes(caplog, parser):
    """Test that a warning is triggered when the user specifies both 'maxtem' and 'modes' \
    commands."""
    with caplog.at_level(logging.WARNING):
        parser.parse(
            """
        maxtem 2
        modes [[1, 0], [0, 1], [2, 0], [0, 2], [1, 1]]
        """
        )
        assert "Both 'maxtem' and 'modes' commands were specified" in caplog.text
