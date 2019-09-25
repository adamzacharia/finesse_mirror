import numpy as np
import matplotlib.pyplot as plt
import finesse

from finesse.detectors import CCD

CODE = """
l L0 P=1

s s2 L0.p1 ITM.p1 L=1

m ITM R=0.99 T=0.01

gauss L0.p1.o q=(-2+3j)
maxtem 2

xaxis &ITM.xbeta 0 100u 400 lin
"""

ifo = finesse.parse(CODE)
ifo.model.add(CCD("ccd", ifo.model.ITM.p1.o, 0, 0, f=0, image=False))

out = ifo.run()
out.plot()

#print(out["ccd"])
