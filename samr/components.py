#TODO: Change default values to use kat.ini values
#TODO: Add the rest of the components

class Component:
    def __str__(self):
        return self.name

class Laser(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.P = float(args[i])
        i += 1
        self.f = float(args[i])
        i += 1
        if (len(args) == 6):
            self.phase = float(args[i])
            i += 1
        else:
            self.phase = 0
        self.nodes.append(args[i])

class Squeezer(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.f = float(args[i])
        i += 1
        self.r = float(args[i])
        i += 1
        self.angle = float(args[i])
        i += 1
        self.nodes.append(args[i])

class Mirror(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.R = float(args[i])
        i += 1
        self.T = float(args[i])
        i += 1
        self.phi = float(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Space(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.L = float(args[i])
        i += 1
        if (len(args) == 6):
            self.n = float(args[i])
            i += 1
        else:
            self.n = 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Beamsplitter(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.R = float(args[i])
        i += 1
        self.T = float(args[i])
        i += 1
        self.phi = float(args[i])
        i += 1
        self.alpha = float(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Isolator(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.S = float(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Modulator(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.f = float(args[i])
        i += 1
        self.midx = float(args[i])
        i += 1
        self.order = int(args[i])
        i += 1
        self.mode = args[i]
        i += 1
        if (len(args) == 9):
            self.phase = float(args[i])
            i += 1
        else:
            self.phase = 0
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Lens(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.f = float(args[i])
        i += 1
        self.nodes.append(args[i])
        i += 1
        self.nodes.append(args[i])

class Photodiode(Component):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = line.strip().split()
        self.mode = args[0]
        i = 1
        self.name = args[i]
        i += 1
        while (i < len(args) - 1):
            self.f.append(float(args[i]))
            i += 1
            if (i < len(args) - 1):
                self.phase.append(float(args[i]))
                i += 1
            else:
                self.phase.append(0)
        self.nodes.append(args[i])

class AmplitudeDetector(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        if (len(args) > 5):
            self.n = float(args[i])
            i += 1
            self.m = float(args[i])
            i += 1
        else:
            self.n = 0
            self.m = 0
        self.f = float(args[i])
        i += 1
        self.nodes.append(args[i])

class QuantumQuadratureDetector(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.f = float(args[i])
        i += 1
        self.phase = float(args[i])
        i += 1
        self.nodes.append(args[i])

class SqueezingDetector(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.f = float(args[i])
        i += 1
        if (len(args) > 5):
            self.n = float(args[i])
            i += 1
            self.m = float(args[i])
            i += 1
        else:
            self.n = 0
            self.m = 0
        self.nodes.append(args[i])

class ShotNoiseDetector(Component):
    def __init__(self, line):
        self.nodes = []
        args = line.strip().split()
        i = 1
        self.name = args[i]
        i += 1
        self.nodes.append(args[i])

class PhotodiodeQuantumNoise(Component):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = line.strip().split()
        self.mode = args[0]
        i = 1
        self.name = args[i]
        i += 1
        self.n = args[i]
        i += 1
        while (i < len(args) - 1):
            self.f.append(float(args[i]))
            i += 1
            if (i < len(args) - 1):
                self.phase.append(float(args[i]))
                i += 1
            else:
                self.phase.append(0)
        self.nodes.append(args[i])

class QuantumShotNoiseDetector(Component):
    def __init__(self, line):
        self.nodes = []
        self.f = []
        self.phase = []
        args = line.strip().split()
        self.mode = args[0]
        i = 1
        self.name = args[i]
        i += 1
        self.n = args[i]
        i += 1
        while (i < len(args) - 1):
            self.f.append(float(args[i]))
            i += 1
            if (i < len(args) - 1):
                self.phase.append(float(args[i]))
                i += 1
            else:
                self.phase.append(0)
        self.nodes.append(args[i])
