# PyFinesse Documentation Files

To build the `.rst` source files for the API run `make apidoc`. This will create
or modify two files (`modules.rst` and `pyfinesse.rst`) within the `source`
directory of this folder.

Then the documentation can be built in several formats by running `make <format>`
where `<format>` can be, for example, `html` or `latex`. The built documentation
files will then be found in `build/` under the directory corresponding to the
format chosen.