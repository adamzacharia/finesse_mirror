"""
Tests laser signal generation from an input at an electrical node by looking
at the generated audio sidebands.
"""
from finesse.parse import KatParser
from finesse.components.node import NodeType
from pykat import finesse
import numpy as np

freq = 5

katfile = f"""
    l l1 1 0 n1
    s s1 0 n1 n2
    m m1 1 0 0 n2 n3
    s s2 0 n3 n4
    l l2 2 0 n4

    fsig sig l1 amp {freq} 0.5 1
"""

k = KatParser()
k.parse(katfile)

ifo = k.build()
ifo.homs.append('00')

carrier, signal = ifo.build()

with carrier, signal:
    # Solve the carrier fields
    carrier.run()
    # Then solve the audio sidebands
    signal.run(carrier)

print("Carrier:")
print(carrier.out / np.sqrt(2))

print("\nSignal:")
print(signal.out / np.sqrt(2))
print(signal.out[signal.field(ifo.l1.n1.i)] / np.sqrt(2))
print(signal.out[signal.field(ifo.l1.n1.o)] / np.sqrt(2))
print(signal.out[signal.field(ifo.l2.n1.i)] / np.sqrt(2))
print(signal.out[signal.field(ifo.l2.n1.o)] / np.sqrt(2))

print("\nFinesse 3")
for comp in ifo.components:
    for node in comp.nodes:
        if node.type != NodeType.OPTICAL:
            continue
        for f in signal.frequencies.values():
            name = f"{comp.name}.{node.port.name}.{node.name} @ {f.order*ifo.fsig}Hz:"
            try:
                print(f"{name: <16} {signal.out[signal.field(node, f.index)]/np.sqrt(2)}")
            except:
                pass


kat = finesse.kat()
kat.parse(katfile)
kat.parse("""
    ad ad1 $fs n1*
    ad ad1m $mfs n1*
    ad ad2 $fs n1
    ad ad2m $mfs n1
    ad ad3 $fs n2*
    ad ad3m $mfs n2*
    ad ad4 $fs n2
    ad ad4m $mfs n2
    ad ad5 $fs n3*
    ad ad5m $mfs n3*
    ad ad6 $fs n3
    ad ad6m $mfs n3
    ad ad7 $fs n4*
    ad ad7m $mfs n4*
    ad ad8 $fs n4
    ad ad8m $mfs n4
    noxaxis
    yaxis abs:deg
""")
out = kat.run()

print("\nFinesse 2")
print(f"l1.n1.i @ {freq}Hz:  {out['ad1']}")
print(f"l1.n1.i @ -{freq}Hz: {out['ad1m']}")
print(f"l1.n1.o @ {freq}Hz:  {out['ad2']}")
print(f"l1.n1.o @ -{freq}Hz: {out['ad2m']}")
print(f"l2.n1.i @ {freq}Hz:  {out['ad7']}")
print(f"l2.n1.i @ -{freq}Hz: {out['ad7m']}")
print(f"l2.n1.o @ {freq}Hz:  {out['ad8']}")
print(f"l2.n1.o @ -{freq}Hz: {out['ad8m']}")
print(f"m1.n1.i @ {freq}Hz:  {out['ad3']}")
print(f"m1.n1.i @ -{freq}Hz: {out['ad3m']}")
print(f"m1.n1.o @ {freq}Hz:  {out['ad4']}")
print(f"m1.n1.o @ -{freq}Hz: {out['ad4m']}")
print(f"m1.n2.i @ {freq}Hz:  {out['ad5']}")
print(f"m1.n2.i @ -{freq}Hz: {out['ad5m']}")
print(f"m1.n2.o @ {freq}Hz:  {out['ad6']}")
print(f"m1.n2.o @ -{freq}Hz: {out['ad6m']}")
