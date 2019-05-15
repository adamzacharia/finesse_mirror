import finesse
from finesse.parse import KatParser

k = KatParser()
k.parse(path="modulator.kat")

ifo = k.build()
ifo.homs.append('00')

carrier = ifo.build()

#print(ifo.frequencies)

with carrier:
    # Solve the carrier fields
    out = carrier.run()

finesse.init_plotting()
out.plot()
