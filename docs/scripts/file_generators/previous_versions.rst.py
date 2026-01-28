#!/bin/env python

import re
import io
import click


PATTERN = re.compile(r"""^`3\.\w*\s+<https://finesse\.ifosim\.org/docs/3\.\w*/>`_""")


@click.command()
@click.argument("output_file", type=click.File("w"), default="-")
@click.option(
    "-i",
    "--input_file",
    help="changelog.rst file",
    type=click.File("r"),
    default="../CHANGELOG.rst",
)
def generate_file(input_file: io.TextIOWrapper, output_file: io.TextIOWrapper) -> None:
    output_file.write(
        "".join(
            [
                f"- {line.strip()}\n"
                for line in input_file.read().split("\n")
                if PATTERN.match(line.strip()) is not None
            ]
        )
    )


if __name__ == "__main__":
    generate_file()
