import finesse

finesse.plotting.use("default")

model = finesse.Kat()
model.parse_legacy_file("modulator.kat")
out = model.run()
out.plot()
