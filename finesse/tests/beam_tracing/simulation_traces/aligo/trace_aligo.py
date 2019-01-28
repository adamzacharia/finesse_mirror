from finesse.parse import KatParser
import pykat.ifo.aligo as aligo
from pykat.tools.detecting import all_bp_detectors

k = KatParser()
with open("../../../aligo/design.kat", "r") as file:
    katfile = file.read()

k.parse(katfile)
ifo = k.build()
ifo.beam_trace()

print("Finesse 3 trace results:")
print("------------------------")
for node in ifo.optical_nodes:
    print("{}.qx = {}".format(node, node.qx))

base = aligo.make_kat("design")
base.parse(all_bp_detectors(base))
base.parse("""
noxaxis
yaxis re:im
""")
out = base.run()
print("\nFinesse 2 trace results:")
print("--------------------------")
for probe in base.detectors.keys():
    print(probe[2:] + " qx = {}".format(out[probe]))
