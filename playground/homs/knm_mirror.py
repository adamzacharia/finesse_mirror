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

#model.add(fd.AmplitudeDetector("ad00", model.M1.n2.o, 0, 0, 0))

carrier = model.build()[0]
#out = finesse.Output(model, 1)

with carrier:
    carrier.run()
    #out.update(0)
    print(model.M1.K11)
