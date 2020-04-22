import finesse

aLIGO = finesse.Model()
aLIGO.parse_legacy_file("design.kat")

print(f"Finesse 3 cavSRY gx, gy = {aLIGO.cavSRY.g}")

import pykat

base = pykat.finesse.kat("design.kat")
base.verbose = False

base.parse(
    """
maxtem 0

cp cavSRY x stability
cp cavSRY y stability

noxaxis
"""
)
out = base.run()

gx = 0.5 * (1 + out["cavSRY_x_stability"])
gy = 0.5 * (1 + out["cavSRY_y_stability"])

print(f"Finesse 2 cavSRY gx, gy = ({gx}, {gy})")
