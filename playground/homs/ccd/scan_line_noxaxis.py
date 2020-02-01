import numpy as np

import finesse

finesse.plotting.init()

ifo = finesse.parse(
    """
l L0 P=1

s s2 L0.p1 ITM.p1

m ITM R=0.99 T=0.01

gauss gL0 L0.p1.o w0=1m z=0
maxtem 4

line refl_scan_line ITM.p1.o npts=400 direction=x x=4 y=0 f=0
"""
)

m = ifo.model
out = finesse.analysis.x2axis(m.gL0.z, 0, 2, 50, m.ITM.xbeta, 0, 400e-6, 50,).run()
out.plot()
