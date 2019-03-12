import matplotlib.pyplot as plt
import numpy as np
import finesse
from finesse.parse import KatParser

k = KatParser()
k.parse(path="modulator.kat")

ifo = k.build()
ifo.homs.append('00')

carrier = ifo.build()

with carrier:
    # Solve the carrier fields
    carrier.run()

finesse.init_plotting()
out = carrier.detector_out
plt.figure()
plt.plot(carrier.x, np.abs(out["bessel0"]), label="bessel0", color="r")
plt.plot(carrier.x, np.abs(out["bessel1"]), label="bessel1", color="g")
plt.plot(carrier.x, np.abs(out["bessel2"]), label="bessel2", color="b")
plt.plot(carrier.x, np.abs(out["bessel3"]), label="bessel3", color="m")
plt.legend()
plt.show()
