import numpy as np

import finesse
import finesse.components as fc
import finesse.detectors as fd

model = finesse.Model(maxtem=1)
L0_P = 1
model.add(fc.Laser("L0", P=L0_P))
model.add(fc.Nothing("END"))
model.connect(model.L0.n1, model.END.n1, L=1)
model.L0.n1.o.q = -1.4 + 0.8j
model.L0.tem(1, 0, 0.5)
model.L0.tem(0, 1, 0.25)

model.add(fd.AmplitudeDetector("ad00", model.L0.n1.o, 0, 0, 0))

carrier = model.build()
out = finesse.Output(carrier, 1)

with carrier:
    carrier.run()
    carrier.M().print_matrix()
    carrier.M().print_rhs()
    out.update(0)

assert(np.isclose(L0_P, np.abs(out["ad00"])**2))
