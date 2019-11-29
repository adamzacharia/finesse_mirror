from finesse.parse.legacy import KatParser

if __name__ == "__main__":
    from _profile import profile
else:
    from . import profile

k = KatParser()
with open("../aligo/design.kat", "r") as file:
    katfile = file.read()

k.parse(katfile)
model = k.build()
ifo = model.model

profile("aligo_beamtrace_profile.prof", statement="ifo.beam_trace()")
