import copy
from difflib import HtmlDiff, unified_diff
import re
from typing import TYPE_CHECKING

from finesse.env import is_interactive

if TYPE_CHECKING:
    from finesse.components.general import Connector


class ConnectorReplacer:

    def __init__(self, katscript, connector: Connector) -> None:
        self.katscript: str = katscript
        self.connector: Connector = connector

    def replace(self, sub: str, p_in: str, p_out: str, verbose: bool = True) -> str:
        # prevent circular import
        from finesse.script.spec import KATSPEC

        if not sub.endswith("\n"):
            sub += "\n"

        # katscript allows arbitrary amount of spaces between elements

        # need to get all the allowed names
        aliases = KATSPEC.elements[self.connector.__class__.__name__].aliases

        # don't override, so you could call this multiple times
        new_kat = copy.copy(self.katscript)

        for alias in aliases:
            new_kat = re.sub(f"{alias}\\s+{self.connector.name}.*?\\n", sub, new_kat)

        # replace ports (assume all spaces use the short 's' name)
        new_kat = re.sub(f"(s.*)({self.connector.name}\\.p1)", r"\1" + p_in, new_kat)
        new_kat = re.sub(f"(s.*)({self.connector.name}\\.p2)", r"\1" + p_out, new_kat)

        # remove comments (maybe not good)
        new_kat = new_kat.replace(
            "# Items below could not be matched to original script, or were not present when the model was originally parsed.",
            "",
        )
        new_kat = new_kat.strip()
        # maybe more helpful is to print a diff?
        if verbose:
            print_diff(self.katscript.strip(), new_kat)
        return new_kat


def print_diff(old: str, new: str) -> None:
    if is_interactive():
        from IPython.display import HTML, display

        display(HTML(HtmlDiff().make_table(old.splitlines(), new.splitlines())))
    else:
        for line in unified_diff(old.splitlines(), new.splitlines()):
            print(line)
