import numpy as np

import finesse
import finesse.components as fc
import finesse.detectors as fd

model = finesse.Model(maxtem=2)
L0_P = 1
model.add(fc.Laser("L0", P=L0_P))
model.add(fc.Nothing("END"))
model.connect(model.L0.n1, model.END.n1, L=1)
model.L0.n1.o.q = -1.4 + 0.8j
model.L0.tem(1, 0, 0.5)
model.L0.tem(0, 1, 0.25)

model.add(fd.AmplitudeDetector("ad00", model.L0.n1.o, 0, 0, 0))
model.add(fd.AmplitudeDetector("ad01", model.L0.n1.o, 0, 0, 1))
model.add(fd.AmplitudeDetector("ad10", model.L0.n1.o, 0, 1, 0))

print(model.optical_nodes)

carrier = model.build()
out = finesse.Output(1, carrier)

with carrier:
    carrier.run()
    #carrier.print_matrix()
    out.update(0)

for comp in model.components:
    for node in comp.nodes:
        if node.type == fc.NodeType.OPTICAL:
            print(node.full_name, carrier.findex(node, 0))

assert(np.isclose(0.25*L0_P, np.abs(out["ad01"])**2))
