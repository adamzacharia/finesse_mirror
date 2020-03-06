import finesse
import pykat
from pykat.tools.detecting import generate_amp_detectors

import numpy as np
import matplotlib.pyplot as plt

# finesse.plotting.init()

# finesse.LOGGER.setLevel("INFO")

code = """
l L0 1 0 0 nin

s s0 6 nin n0

gauss g1 m1 n0 14.8m -4

m1 m1 0.8 0 0 n0 n1

gauss* g2 m1 n1 0 1224.7448713915887

noxaxis

maxtem 4

yaxis abs:deg
"""

model = finesse.parse(code, True)
ifo = model.model
ifo.add_all_ad(ifo.m1.p1.o)
out = model.run()
ifo.print_mismatches()

base = pykat.finesse.kat(kat_code=code)
base.verbose = False
base.parse(generate_amp_detectors("n0", ifo.maxtem))
out2 = base.run()

temsize = ifo.maxtem + 1
for n in range(temsize):
    for m in range(temsize - n):
        print(
            f"ad{n}{m} = {out2[f'ad{n}{m}']} [FINESSE2]        {out[f'ad{n}{m}_n0']} [FINESSE3]"
        )
