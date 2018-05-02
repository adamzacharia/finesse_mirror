import re

def check_name(name):
    """Checks the validity of a component or node name.

    Parameters
    ----------
    name : str
        The name to check.
    
    Returns
    -------
    name : str
        The name passed to this function if valid.
    
    Raises
    ------
    Exception
        If `name` contains non-alphanumeric / underscore characters.
    """
    if not re.compile("^[a-zA-Z0-9_]*$").match(name):
        raise Exception("Name `{}` is not valid. Alphanumeric and underscores only".format(name))
    return name