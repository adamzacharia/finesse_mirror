#!/bin/env python

import io
import click


@click.command()
@click.argument("output_file", type=click.File("w"), default="-")
def generate_file(output_file: io.TextIOWrapper) -> None:

    out = (
        "======================\n" "Quick syntax reference\n" "======================\n"
    )

    output_file.write(out)


if __name__ == "__main__":
    generate_file()
