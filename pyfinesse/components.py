#TODO: Change default values to use kat.ini values
#TODO: Add the rest of the components

import numpy as np
from collections import deque
from pyfinesse.parsing import parseFloat

class Component:
    def __str__(self):
        return self.name

class Detector:
    pass

class Laser(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.P = parseFloat(args.popleft())
        self.f = parseFloat(args.popleft())
        if (len(args) > 1):
            self.phase = parseFloat(args.popleft())
        else:
            self.phase = 0
        self.nodes.append(args.popleft())

class Squeezer(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.r = parseFloat(args.popleft())
        self.angle = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class Mirror(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        mode = args.popleft()
        self.name = args.popleft()
        if mode == 'm':
            self.R = parseFloat(args.popleft())
            self.T = parseFloat(args.popleft())
            self.loss = 1 - self.R - self.T
        elif mode == 'm1':
            self.T = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.R = 1 - self.loss - self.T
        elif mode == 'm2':
            self.R = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.T = 1 - self.loss - self.R
        self.phi = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Space(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.L = parseFloat(args.popleft())
        if (len(args) > 2):
            self.n = parseFloat(args.popleft())
        else:
            self.n = 1
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Beamsplitter(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        mode = args.popleft()
        self.name = args.popleft()
        if mode == 'bs':
            self.R = parseFloat(args.popleft())
            self.T = parseFloat(args.popleft())
            self.loss = 1 - self.R - self.T
        elif mode == 'bs1':
            self.T = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.R = 1 - self.loss - self.T
        elif mode == 'bs2':
            self.R = parseFloat(args.popleft())
            self.loss = parseFloat(args.popleft())
            self.T = 1 - self.loss - self.R
        self.phi = parseFloat(args.popleft())
        self.alpha = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Isolator(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.S = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Modulator(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.midx = parseFloat(args.popleft())
        self.order = int(args.popleft())
        self.mode = args.popleft()
        if (len(args) > 2):
            self.phase = parseFloat(args.popleft())
        else:
            self.phase = 0
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Lens(Component):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.nodes.append(args.popleft())
        self.nodes.append(args.popleft())

class Photodiode(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())

class AmplitudeDetector(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        if (len(args) > 5):
            self.n = parseFloat(args.popleft())
            self.m = parseFloat(args.popleft())
        else:
            self.n = 0
            self.m = 0
        self.f = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class QuantumQuadratureDetector(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        self.phase = parseFloat(args.popleft())
        self.nodes.append(args.popleft())

class SqueezingDetector(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.f = parseFloat(args.popleft())
        if (len(args) > 5):
            self.n = parseFloat(args.popleft())
            self.m = parseFloat(args.popleft())
        else:
            self.n = 0
            self.m = 0
        self.nodes.append(args.popleft())

class ShotNoiseDetector(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        args = deque(line.strip().split())
        args.popleft()
        self.name = args.popleft()
        self.nodes.append(args.popleft())

class PhotodiodeQuantumNoise(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        self.n = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())

class QuantumShotNoiseDetector(Component, Detector):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = deque(line.strip().split())
        self.mode = args.popleft()
        self.name = args.popleft()
        self.n = args.popleft()
        while (len(args) > 1):
            self.f.append(parseFloat(args.popleft()))
            if (len(args) > 1):
                self.phase.append(parseFloat(args.popleft()))
            else:
                self.phase.append(0)
        self.nodes.append(args.popleft())
