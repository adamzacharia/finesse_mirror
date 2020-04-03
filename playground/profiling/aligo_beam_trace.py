import finesse

if __name__ == "__main__":
    from _profile import profile
else:
    from . import profile

model = finesse.Kat()
model.parse_legacy_file("../aligo/design.kat")
ifo = model.model

profile("aligo_beamtrace_profile.prof", statement="ifo.beam_trace()")
