# Finesse3 bug report

## Environment

- **Finesse version:** `3.0b2.dev5+ge63a1e732`
- **Python version:** `3.13.11 | packaged by conda-forge | (main, Dec  6 2025, 11:24:03) [GCC 14.3.0]`
- **Platform:** `Linux x86_64`

## Entry point

`/home/miron/miniforge3/envs/finesse3/bin/python`

### Arguments

`/home/miron/miniforge3/envs/finesse3/lib/python3.13/site-packages/ipykernel_launcher.py` `-f` `/tmp/tmpm4deus62.json` `--HistoryManager.hist_file=:memory:`

## Stack trace

```text
Traceback (most recent call last):
  File "/tmp/ipykernel_156416/3840209720.py", line 4, in <module>
    1 / 0
    ~~^~~
ZeroDivisionError: division by zero

```

## Package versions

```text
re == 2.2.1
markupsafe == 3.0.3
zlib == 1.0
json == 2.0.9
ipaddress == 1.0
jinja2 == 3.1.6
sphinx == 8.2.3
docutils == 0.21.2
optparse == 1.5.3
pygments == 2.19.2
argparse == 1.1
logging == 0.5.1.2
_decimal == 1.70
decimal == 1.70
babel == 2.17.0
pytz == 2025.2
packaging == 25.0
sphinx_jinja2_compat == 0.4.1
platform == 1.0.8
zmq == 27.1.0
traitlets == 5.14.3
jupyter_core == 5.9.1
_ctypes == 1.1.0
ctypes == 1.1.0
colorama == 0.4.6
_curses == b'2.2'
socketserver == 0.4
dateutil == 2.9.0.post0
six == 1.17.0
msgpack == 1.1.2
platformdirs == 4.5.1
jupyter_client == 8.8.0
ipykernel == 7.1.0
executing == 2.2.1
pure_eval == 0.2.3
stack_data == 0.6.3
decorator == 5.2.1
wcwidth == 0.2.14
prompt_toolkit == 3.0.52
parso == 0.8.5
jedi == 0.19.2
IPython == 9.9.0
comm == 0.2.3
psutil == 7.2.1
debugpy == 1.8.19
pydevd == 3.2.3
numpy == 2.4.1
Cython == 3.2.4
cython == 3.2.4
scipy == 1.17.0
charset_normalizer == 3.4.4
spellchecker == 0.8.0
quantiphy == 2.21
csv == 1.0
click == 8.3.1
dill == 0.4.0
networkx == 3.6.1
wrapt == 1.17.3
deprecated == 1.3.1
numpydoc == 1.10.0
more_itertools == 10.8.0
PIL == 12.1.0
defusedxml == 0.7.1
pyparsing == 3.3.1
cycler == 0.12.1
kiwisolver == 1.4.9
matplotlib == 3.10.8
h5py == 3.15.1
tqdm == 4.67.1
ipywidgets == 8.1.8
finesse == 3.0b2.dev5+ge63a1e732

```
