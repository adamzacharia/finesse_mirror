import finesse
import finesse.components as fc
import finesse.detectors as fd

model = finesse.Model(spatial_type=finesse.SpatialType.MODAL, maxtem=0)
#model = finesse.Model()
model.add(fc.Laser("L0"))
model.L0.n1.o.q = -1.4 + 0.8j
#model.L0.tem(1, 0, 0.5)
#model.L0.tem(0, 1, 0.25)

#model.add(fd.PowerDetector("pdt", model.L0.n1.o))
model.add(fd.AmplitudeDetector("ad00", model.L0.n1.o, 0))

carrier = model.build()
out = finesse.Output(carrier, 1)

with carrier:
    carrier.run()
    out.update(0)

print(out["ad00"])


