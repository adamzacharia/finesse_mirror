import re

def check_name(name):
    """Checks the validity of a component or node name, must contain
    alphanumeric and/or underscore characters only.

    :param name: The name to check.
    :type name: str.
    :returns: The name if valid, otherwise raises an Exception.
    :raises: Exception.
    """
    if not re.compile("^[a-zA-Z0-9_]*$").match(name):
        raise Exception("Name `{}` is not valid. Alphanumeric and underscores only".format(name))
    return name