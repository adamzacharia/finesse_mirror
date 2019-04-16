"""
Minimal example of the new frequency handling in Finesse 3.

Frequencies can be defined via the `freq` command, and components can use
linear combinations of these frequencies as arguments, e.g. 3*($f1+$f2).
"""
import finesse
from finesse.parse import KatParser

k = KatParser()

k.parse("""
    freq f1 0
    freq fmod 40k

    l l1 1 $f1 n0
    s s1 0 n0 n1
    mod eo1 $fmod .05 5 pm n1 n3
    s s2 0 n3 n4
    mod eo2 2*($fmod+$fmod) .5 5 pm n4 n2
    ad bessel0 $f1 n2
    ad bessel1 $fmod n2
    ad bessel2 2*$fmod n2
    ad bessel3 3*$fmod n2
    xaxis eo1 midx lin 0 10 1000
    yaxis lin abs:deg
""")


ifo = k.build()
ifo.homs.append('00')

carrier = ifo.build()

with carrier:
    # Solve the carrier fields
    out = carrier.run()

finesse.init_plotting()
out.plot()
