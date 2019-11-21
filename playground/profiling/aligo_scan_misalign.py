import cProfile
import pstats

from finesse.detectors import PowerDetector
from finesse.parse.legacy import KatParser
from finesse.analysis import xaxis

k = KatParser()
with open("../aligo/design.kat", "r") as file:
    katfile = file.read()

k.parse(katfile)
model = k.build()

ifo = model.model

ifo.maxtem = 6
ifo.add(PowerDetector("pd_out", ifo.BS.p4.o))

#cProfile.run("xaxis(ifo.ITMX.xbeta, 0, 100e-6, 10).run()", "aligo_misalign.prof")
cProfile.run("xaxis(ifo.ITMX.phi, -180, 180, 200).run()", "aligo_misalign.prof")

p = pstats.Stats("aligo_misalign.prof")
p.sort_stats("time")
p.print_stats(40)
