import finesse

import finesse.components as fc
import finesse.detectors as fd

from finesse.utilities.xaxis import xaxis

finesse.LOGGER.setLevel("INFO")

model = finesse.Model(maxtem=0)

model.chain(
    fc.Laser("L0"), 0.5,
    fc.Mirror("ITM", Rc=-2.5, R=0.99, T=0.01), 1.0,
    fc.Mirror("ETM", Rc=2.5, R=0.99, T=0.01)
)
model.add(fc.Cavity("FP", model.ITM.p2.o, model.ITM.p2.i))

#model.L0.p1.o.q = -1 + 0.8j

model.tag_node(model.ETM.p2.o, "nTRNS")
model.tag_node(model.ITM.p1.o, "nREFL")

model.add(fd.AmplitudeDetector("ad00_TRNS", model.nTRNS, 0))
model.add(fd.PowerDetector("pTRNS", model.nTRNS))

out = xaxis(model.ETM.phi, -180, 180, 100)

print(out["pTRNS"])
