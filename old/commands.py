from collections import deque
import numpy as np
from pyfinesse.parsing import parseFloat

class AbstractBaseCommand:
    pass

class Xaxis(AbstractBaseCommand):
    def __init__(self, line):
        args = deque(line.strip().split())
        args.popleft()
        self.comp = [args.popleft(), None]
        self.param = args.popleft()
        self.scale = args.popleft()
        self.min = parseFloat(args.popleft())
        self.max = parseFloat(args.popleft())
        self.steps = int(parseFloat(args.popleft()))
