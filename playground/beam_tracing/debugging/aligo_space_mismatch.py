import cProfile
import pstats

from finesse.detectors import PowerDetector
from finesse.parse.legacy import KatParser
from finesse.analysis import xaxis

from finesse import LOGGER

#LOGGER.setLevel("INFO")

k = KatParser()
with open("../../aligo/design.kat", "r") as file:
    katfile = file.read()

k.parse(katfile)
model = k.build()

ifo = model.model

ifo.maxtem = 6
ifo.add(PowerDetector("pd_out", ifo.BS.p4.o))

#ifo.beam_trace_logging.ABCDs = True
#ifo.beam_trace_logging.results = True

xaxis(ifo.ITMX.xbeta, 0, 100e-6, 100).run().plot()
