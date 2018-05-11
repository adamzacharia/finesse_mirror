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

def apply_ABCD(Mabcd, q1, nr1, nr2):
    # TODO: replace pykat BeamParam with finesse BeamParam object
    from pykat.optics.gaussian_beams import BeamParam
    q1 = complex(q1)
    return BeamParam(
        nr=nr2,
        q=nr2 * (Mabcd[0, 0] * q1/nr1 + Mabcd[0, 1]) / (Mabcd[1, 0] * q1/nr1 + Mabcd[1, 1])
    )
