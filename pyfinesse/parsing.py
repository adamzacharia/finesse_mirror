import re

def preprocess(code):
    """Preprocess constants and comments in a piece of finesse code.

    Parameters
    ----------
    code : str

      Finesse code block.

    Returns
    -------
    The preprocessed code.
    """
    consts = {}
    for line in code.splitlines():
        line = line.strip()
        line_split = re.split('\s+', line)
        if line_split[0] == 'const':
            code = code.replace("$" + line_split[1], line_split[2])
    lines = code.splitlines()
    for line in lines[:]:
        line_split = re.split('\s+', line.strip())
        if (line_split[0] == ''
            or line_split[0] == 'const'
            or line_split[0][0] == '#'):
            lines.remove(line)
    return '\n'.join(lines)

def parseFloat(string):
    """Parse a float string.

    Parameters
    ----------
    string : str

      The string to parse.

    Returns
    -------
    The parsed float.
    """
    try:
        return float(string)
    except ValueError:
        suffix = string[-1]
        multiplier = 1
        if suffix == 'u':
            multiplier = 1E-6
        elif suffix == 'm':
            multiplier = 1E-3
        elif suffix == 'k':
            multiplier = 1E3
        elif suffix == 'M':
            multiplier = 1E6
        elif suffix == 'G':
            multiplier = 1E9
        return float(string[:-1]) * multiplier
