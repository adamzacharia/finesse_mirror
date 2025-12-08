#!/bin/env python

import io
import requests
import click


@click.command()
@click.argument("output_file", type=click.File("w"), default="-")
def generate_file(output_file: io.TextIOWrapper) -> None:
    headers = {"accept": "application/x-bibtex"}
    response = requests.get("https://zenodo.org/api/records/12662017", headers=headers)
    response.encoding = "utf-8"

    output_file.write(response.text)


if __name__ == "__main__":
    generate_file()
