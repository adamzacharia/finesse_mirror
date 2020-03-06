import finesse
import pykat
from pykat.tools.detecting import generate_amp_detectors

import numpy as np
import matplotlib.pyplot as plt

finesse.plotting.init()

# finesse.LOGGER.setLevel("INFO")

code = """
l L0 1 0 0 nin

s s0 6 nin n0

gauss g1 m1 n0 14.8m -4

m1 m1 0.8 0 0 n0 n1
s s1 3000 n1 n2
m1 m2 50u 50u 0 n2 n3

attr m2 Rc 3500

noxaxis

cav NC m1 n1 m2 n2
maxtem 2

yaxis abs:deg
"""


# plt.figure()

model = finesse.parse(code, finesse2=True)
ifo = model.model
ifo.add_all_ad(ifo.m1.p1.o, 0)
out = model.run()

# print(ifo.last_trace)
# plt.plot(out.x1, out["pdo"], label="Finesse 3")

# print(finesse.knm.log_knm_matrix(ifo.m1.K12, ifo.homs))
# print(ifo.m1.k("12", 0, 0, 0, 2))
# print(ifo.m1.k("21", 0, 0, 0, 2))


kat = pykat.finesse.kat()
kat.verbose = False
kat.parse(code)
kat.parse(generate_amp_detectors("n0", ifo.maxtem))
# kat.parse("debug 512")
# kat.parse("trace 16")
# kat.parse("printmatrix")
out2 = kat.run()

temsize = ifo.maxtem + 1
for n in range(temsize):
    for m in range(temsize - n):
        print(
            f"ad{n}{m} = {out2[f'ad{n}{m}']} [FINESSE2]        {out[f'ad{n}{m}_n0']} [FINESSE3]"
        )

# print(out2.stdout)

fig_m1_K11 = finesse.plotting.plot_knm_matrix(ifo.m1.K11, ifo.homs, show=False)
fig_m1_K11.axes[0].set_title("m1 K11")
fig_m1_K22 = finesse.plotting.plot_knm_matrix(ifo.m1.K22, ifo.homs, show=False)
fig_m1_K22.axes[0].set_title("m1 K22")

fig_m1_K12 = finesse.plotting.plot_knm_matrix(ifo.m1.K12, ifo.homs, show=False)
fig_m1_K12.axes[0].set_title("m1 K12")
fig_m1_K21 = finesse.plotting.plot_knm_matrix(ifo.m1.K21, ifo.homs, show=False)
fig_m1_K21.axes[0].set_title("m1 K21")

# plt.show()

# plt.plot(out.x, out["pdo"], label="Finesse 2")

# plt.xlabel("m2 xbeta")
# plt.ylabel("Amplitude")

# plt.legend()
# plt.show()
