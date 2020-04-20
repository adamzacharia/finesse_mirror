import finesse

if __name__ == "__main__":
    from _profile import profile
else:
    from . import profile

model = finesse.Model()
model.parse_legacy(
    """
l L0 1 0 n0

s s0 1 n0 nITM1

m ITM 0.99 0.01 0 nITM1 nITM2

attr ITM Rc -10

gauss gL0 L0 n0 10u 0
maxtem 6

xaxis ITM xbeta lin 0 100u 100

pd R nITM1
"""
)

profile("misaligned_mirror.prof")
