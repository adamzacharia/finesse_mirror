import numpy as np
import matplotlib.pyplot as plt
import finesse

from finesse.detectors import CCD

CODE = """
l L0 1 0 n0

s s2 1 n0 nITM1

m ITM 0.99 0.01 0 nITM1 nITM2
#attr ITM xbeta 100u

gauss* gL0 L0 n0 -2 3
maxtem 2

tem L0 1 0 0.8 0
tem L0 0 0 0 0

noxaxis
"""

ifo = finesse.parse(CODE)
ifo.add(CCD("ccd", ifo.ITM.p1.o, 5e-3, 5e-3, 100, f=0, scale_to_waist=False))

out = ifo.run()
#out.plot("ccd")

#print(ifo.ccd.at(y=0, magnitude=True))

fig = plt.figure()
plt.plot(ifo.ccd.x, ifo.ccd.at(y=0, magnitude=True))
plt.show()
