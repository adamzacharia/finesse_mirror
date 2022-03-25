try:
    from finesse_ligo import *
except ImportError:
    raise ImportError("finesse_ligo package cannot be found. To use the LIGO specific tools please install the finesse_ligo package: pip install finesse_ligo")