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
    
    signal.M().set_rhs(signal.field(ifo.m1.mech.z), 1)
    signal.M().print_rhs()
    # Then solve the audio sidebands
    signal.run(carrier, fill_rhs=False, zero_rhs=False) # use a manual RHS vector
    signal.M().print_rhs()
    #signal.print_matrix()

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
