#!/bin/env python

import io
import click
import dataclasses


@dataclasses.dataclass
class Contributor:
    name: str
    affiliation: str | None = None
    description: str | None = None
    image: str | None = None


core_dev_text = """
Core Finesse development:
-------------------------
"""


core_dev_info = [
    Contributor(
        name="Andreas Freise",
        image="/images/andreas.jpg",
        affiliation="Vrije Universiteit Amsterdam and Nikhef",
        description="Project lead",
    ),
    Contributor(
        name="Daniel Brown",
        image="/images/daniel.jpg",
        affiliation="University of Adelaide",
        description="Project and programming lead",
    ),
    Contributor(
        name="Miron Van Der Kolk",
        image="/images/miron.jpeg",
        affiliation="Nikhef",
        description="Core developer. Development of polarisation features as well as "
        "maintenance and improvements to |Finesse| on all fronts.",
    ),
    Contributor(
        name="Samuel Rowlinson",
        image="/images/sam.jpg",
        affiliation="University of Birmingham",
        description="Developer with key contributions to the beam tracing, higher-order "
        "modes features, integration with Cython, the code structure and design, "
        "and the Sphinx documentation.",
    ),
    Contributor(
        name="Philip Jones",
        image="/images/philip.jpg",
        affiliation="University of Birmingham",
        description="Developer with key contributions to the quantum noise implementation, "
        "signal and noise features, the legacy parser, and the external "
        "Jupyter and Pygments extensions.",
    ),
    Contributor(
        name="Sean Leavey",
        image="/images/sean.jpg",
        affiliation="Albert-Einstein-Institute Hannover",
        description="Developer with key contributions to the new "
        "KatScript syntax, parser and command line interface, test suite, continuous "
        "integration tooling, the code structure and design, and the documentation.",
    ),
]


def core_dev_fmt(c: Contributor):
    return f"""
.. only:: html

    .. cssclass:: avatar
    .. figure:: {c.image}

.. cssclass:: avatar-text
**{c.name}**, {c.affiliation}: {c.description}
"""


dev_contrib_text = """
Contributors to the Finesse development
---------------------------------------

Contributors to the |Finesse| 3 code are listed below. Other contributions to earlier
versions are described in the :ref:`History <history>` section.
"""

dev_contrib_info = [
    Contributor(
        name="Aaron Jones",
        affiliation="University of Western Australia",
        description="developer with key contributions to the test suite, "
        "|Finesse| validation, documentation and continous integration. Primary developer of the "
        "BrumSoftTest validation tool, which was developed for |Finesse| validation.",
    ),
    Contributor(
        name="Mischa Sallé",
        affiliation="Nikhef",
        description=None,
    ),
    Contributor(
        name="Jan Just Keijser",
        affiliation="Nikhef",
        description=None,
    ),
    Contributor(
        name="Duncan Macleod",
        affiliation="Cardiff University",
        description="Conda packaging, Windows fixes",
    ),
    Contributor(
        name="Alexei Ciobanu",
        affiliation="University of Adelaide",
        description="faster map integration code",
    ),
    Contributor(
        name="Lee McCuller",
        affiliation=None,
        description=None,
    ),
    Contributor(
        name="Huy Tuong Cao",
        affiliation="University of Adelaide",
        description="testing of thermal effects and FEA comparisons",
    ),
    Contributor(
        name="Paul Hapke",
        affiliation="Albert-Einstein-Institute Hannover",
        description=None,
    ),
    Contributor(
        name="Kevin Kuns",
        affiliation="MIT, LIGO and Cosmic Explorer",
        description="Contributions on new tests, bug fixes, and harrassing "
        "project lead and programming lead for new features and user interface improvements.",
    ),
]


def dev_contrib_fmt(c: Contributor):
    return "".join(
        [
            f"* **{c.name}**",
            f", {c.affiliation}" if c.affiliation else "",
            f": {c.description}" if c.description else "",
        ]
    )


other_contrib_text = """
Contributions to testing, documenting and training
--------------------------------------------------
"""

other_contrib_info = [
    Contributor(
        name="Anna Green",
        affiliation="University of Florida",
        description="LIGO training session, syntax reference and cheatsheet, "
        "|Finesse| workshops and ...",
    ),
    Contributor(
        name="Sean Leavey",
        affiliation="AEI",
        description="|Finesse| workshop, |Finesse| manual, Ifosim logbook and ...",
    ),
    Contributor(
        name="Daniel Töyrä",
        affiliation=None,
        description=None,
    ),
    Contributor(
        name="Charlotte Bond",
        affiliation=None,
        description="|Finesse| notes and papers",
    ),
    Contributor(
        name="Daniel Brown and Andreas Freise",
        affiliation=None,
        description="Original |Finesse| manual and related papers, Finesse workshops and ...",
    ),
]


def other_contrib_fmt(c: Contributor):
    return "".join(
        [
            f"* {c.name}",
            f", {c.affiliation}" if c.affiliation else "",
            f": {c.description}" if c.description else "",
        ]
    )


@click.command()
@click.argument("output_file", type=click.File("w"), default="-")
def generate_file(output_file: io.TextIOWrapper) -> None:
    out = []
    for txt, info, fmt in [
        (core_dev_text, core_dev_info, core_dev_fmt),
        (dev_contrib_text, dev_contrib_info, dev_contrib_fmt),
        (other_contrib_text, other_contrib_info, other_contrib_fmt),
    ]:
        out.extend([txt, *[fmt(info) for info in info]])
    output_file.write("\n".join(out))


if __name__ == "__main__":
    generate_file()
