import finesse

finesse.plotting.use("default")

model = finesse.build_legacy("modulator.kat")
out = model.run()
out.plot()
