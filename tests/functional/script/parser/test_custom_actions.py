"""Kat file parser custom action tests."""


def test_custom_action_registration(parser, mock_katspec_instance, custom_action):
    """Test that registering a custom action works."""
    mock_katspec_instance.register_action("custom_action", custom_action)

    model = parser.parse(
        """
        mirror m1 R=1 T=0
        analysis custom_action m1.R lin 0 90 1000
        """
    )
    assert model.analysis.name == "custom_action"
