import os
import cProfile
import pstats

def profile(filename, statement="model.run()", sort="time", num=25):
    cProfile.run(statement, filename)
    p = pstats.Stats(filename)
    p.sort_stats(sort)
    p.print_stats(num)

    if os.path.isfile(filename):
        os.remove(filename)
