import finesse
import pykat

model = finesse.parse("test.kat", True)
model.run()
# ifo = model.model
# print(ifo.ITM.K12[(0, 0, 0, 2)])
# print(ifo.last_trace)

# base = pykat.finesse.kat(kat_file="test.kat")
# base.parse("trace 32")
# out = base.run()
# print(out.stdout)
