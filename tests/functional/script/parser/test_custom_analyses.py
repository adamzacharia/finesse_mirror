"""Kat file parser custom analysis tests."""


def test_custom_analysis_registration(parser, mock_katspec_instance, custom_analysis):
    """Test that registering a custom analysis works."""
    mock_katspec_instance.register_analysis("custom_analysis", custom_analysis)

    model = parser.parse(
        """
        mirror m1 R=1 T=0
        custom_analysis m1.R lin 0 90 1000
        """
    )
    assert model.analysis.name == "custom_analysis"
