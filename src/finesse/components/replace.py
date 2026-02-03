import copy
from difflib import HtmlDiff, unified_diff
import re

# from typing import TYPE_CHECKING

from finesse.env import is_interactive
from finesse.exceptions import FinesseException

# TODO fix type hints?
# if TYPE_CHECKING:
#     from finesse.components.general import Connector


class MissingReplacementError(FinesseException):
    pass


class ConnectorReplacer:

    def __init__(self, katscript, connector) -> None:
        self.katscript: str = katscript
        self.connector = connector

    def replace(
        self,
        sub: str,
        component: str | None = None,
        optical_ports: None | list[str] = None,
        mechanical_ports: None | list[str] = None,
        electrical_ports: None | list[str] = None,
        verbose: bool = True,
    ) -> str:
        # prevent circular import
        from finesse.script.spec import KATSPEC

        if not sub.endswith("\n"):
            sub += "\n"

        # don't override, so you could call this multiple times
        new_kat = copy.copy(self.katscript)

        # need to get all the allowed names
        aliases = KATSPEC.elements[self.connector.__class__.__name__].aliases

        # replace the line constructing the connector we are replacing
        for alias in aliases:
            new_kat = re.sub(
                f"^\\s*?{alias}\\s+{self.connector.name}[\\s#]+.+\n",
                sub,
                new_kat,
                flags=re.M,
            )

        # TODO this also replaces ports as part of nodes, which may not be what the
        # user intended?
        # replace ports wherever they occur
        connector_ports = (
            self.connector.optical_ports,
            self.connector.mechanical_ports,
            self.connector.electrical_ports,
        )
        replacement_ports = (
            optical_ports,
            mechanical_ports,
            electrical_ports,
        )
        for conn_ports, repl_ports in zip(connector_ports, replacement_ports):
            for i, port in enumerate(conn_ports):
                if port.full_name in new_kat:
                    if repl_ports is None:
                        raise MissingReplacementError(
                            f"No replacement port for '{port.full_name}'"
                        )
                    try:
                        replace_port = repl_ports[i]
                    except IndexError:
                        raise MissingReplacementError(
                            f"No replacement port for '{port.full_name}'"
                        )
                    new_kat = new_kat.replace(port.full_name, replace_port)

        # replace references to the component name itself (like in a pendulum)
        # we have to use regex patterns, since, unlike port/node names, a component
        # name can be used inside another name (m m1, m m1_AR)

        lines = new_kat.splitlines(keepends=True)
        patterns = [
            " {} ",  # name surrounded by whitespace
            " {}\n",  # name surrounded by whitespace and newline
            " {}#",  # name directly followed by a comment
            "={} ",  # equal sign and whitespace
            "={}\n",  # equal sign and newline
            "={}#",  # equal sign and comment
            "{}.",  # component parameter being accessed
        ]
        new_kat = ""
        for line in lines:
            for pattern in patterns:
                search = pattern.format(self.connector.name)
                if search in line:
                    if component is None:
                        raise ValueError(
                            f"No replacement for '{self.connector.name}' in line '{line}'"
                        )
                    replace = pattern.format(component)
                    line = line.replace(search, replace)
            new_kat += line

        # TODO what about being used in symbolics?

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
