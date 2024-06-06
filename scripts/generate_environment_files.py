#!/usr/bin/env python

from __future__ import annotations

# not present on older python versions?
import yaml
from pathlib import Path

try:
    import tomllib

    # tomllib not available in python < 3.11
except ImportError:
    try:
        import tomli as tomllib
    except ImportError as e:
        raise ImportError("This pre-commit hook requires tomli on python < 3.11") from e

ROOT = Path(__file__).absolute().parent.parent
PYPROJECT_TOML = ROOT / "pyproject.toml"
ENVIRONMENT_YML = ROOT / "environment.yml"
ENVIRONMENT_WIN_YML = ROOT / "environment-win.yml"

with open(PYPROJECT_TOML, "rb") as f:
    toml = tomllib.load(f)

deps = list(toml["project"]["dependencies"])
deps.insert(0, r"\# Runtime dependencies")

env_yml = {"channels": ["conda-forge"], "dependencies": deps}

with open("test.yml", "w") as f:
    yaml.dump(env_yml, f, indent=4)

with open("test.yml", "r") as f:
    lines = f.readlines()

lines.insert(0, "# Conda development environment for Linux and macOS.\n\n")

for i, line in enumerate(lines):
    try:
        index = line.index(r"\#")
    except ValueError:
        continue
    lines[i] = line[index + 1 :]

with open("test.yml", "w") as f:
    f.writelines(lines)
