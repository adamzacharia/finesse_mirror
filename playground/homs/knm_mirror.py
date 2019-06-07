import numpy as np

import finesse
import finesse.components as fc
import finesse.detectors as fd

model = finesse.Model(maxtem=1)
L0_P = 1
model.add(fc.Laser("L0", P=L0_P))
model.add(fc.Mirror("M1", Rc=-2.5, xbeta=1e-6))
model.connect(model.L0.n1, model.M1.n1, L=1)
model.L0.n1.o.q = -1.4 + 0.8j

model.add(fd.AmplitudeDetector("ad00", model.M1.n2.o, 0, 0, 0))

carrier = model.build()
out = finesse.Output(1, carrier)

with carrier:
    carrier.run()
    out.update(0)

#for comp in model.components:
#    for node in comp.nodes:
#        if node.type == fc.NodeType.OPTICAL:
#            print(node.full_name, carrier.findex(node, 0))

