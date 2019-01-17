from finesse.parse import KatParser
from pykat import finesse

katfile = """
    l l1 1 0 n1
    s s1 0 n1 n2
    m m1 0.99 0.01 0 n2 n3
    fsig sig m1 1 0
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
print(carrier.out)

print("\nSignal:")
print(signal.out)

kat = finesse.kat()
kat.parse(katfile)
kat.parse("""
    ad ad1 1 n1*
    ad ad2 1 n1
    noxaxis
""")
out = kat.run()

print(out["ad1"])
print(out["ad2"])
