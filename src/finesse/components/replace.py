import copy
from difflib import HtmlDiff, unified_diff
import re
from typing import TYPE_CHECKING

from finesse.env import is_interactive
from finesse.exceptions import FinesseException

if TYPE_CHECKING:
    from finesse.components.general import Connector


class MissingReplacementError(FinesseException):
    pass


class ConnectorReplacer:

    def __init__(self, katscript, connector: Connector) -> None:
        self.katscript: str = katscript
        self.connector: Connector = connector

    def replace(
        self,
        sub: str,
        optical_ports: None | list[str] = None,
        mechanical_ports: None | list[str] = None,
        electrical_ports: None | list[str] = None,
        verbose: bool = True,
    ) -> str:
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

        # replace ports wherever they occur
        for i, port in enumerate(self.connector.optical_ports):
            if port.full_name in new_kat:
                if optical_ports is None:
                    raise MissingReplacementError(
                        f"No replacement port for '{port.full_name}'"
                    )
                try:
                    replace_port = optical_ports[i]
                except IndexError:
                    raise MissingReplacementError(
                        f"No replacement port for '{port.full_name}'"
                    )
                new_kat = new_kat.replace(port.full_name, replace_port)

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
