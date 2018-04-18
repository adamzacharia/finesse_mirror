import copy
import networkx as nx
import numpy as np
import pyfinesse.parsing as parsing
from pyfinesse.matrix import Matrix
from pyfinesse.components import *
from pyfinesse.commands import *

class kat:
    object_map = {
        'l' : Laser, 'sq' : Squeezer, 'm' : Mirror, 'm1' : Mirror,
        'm2' : Mirror, 's' : Space, 'bs' : Beamsplitter,
        'bs1' : Beamsplitter, 'bs2' : Beamsplitter,
        'isol' : Isolator, 'mod' : Modulator, 'lens' : Lens,
        'pd' : Photodiode, 'pdS' : Photodiode, 'pdN' : Photodiode,
        'ad' : AmplitudeDetector, 'qd' : QuantumQuadratureDetector,
        'sd' : SqueezingDetector, 'shot' : ShotNoiseDetector,
        'qnoised' : PhotodiodeQuantumNoise,
        'qnoisedS' : PhotodiodeQuantumNoise,
        'qnoisedN' : PhotodiodeQuantumNoise,
        'qshot' : QuantumShotNoiseDetector,
        'qshotS' : QuantumShotNoiseDetector,
        'qshotN' : QuantumShotNoiseDetector
        }
    command_map = {
        'xaxis' : Xaxis, 'x2axis' : Xaxis
        }
    def __init__(self):
        self.graph = None
        self.split_graph = None
        self.comp_list = []
        self.xaxis = None

    def __parse_command(self, cmd):
        if isinstance(cmd, Xaxis):
            if self.xaxis is None:
                self.xaxis = cmd
            else:
                self.x2axis = cmd
         # TODO: statements for other finesse commands
    def parse(self, code):
        """Reads a string of Finesse code and
        builds the configuration into a directed
        graph.

        Parameters
        ----------
        code : str

          Finesse code block.
        """
        config = []
        for line in parsing.preprocess(code).splitlines():
            line = line.strip()
            line_split = line.split(' ')
            try: # component assigning
                obj = self.object_map[line_split[0]](line)
            except KeyError:
                try: # command assigning
                    cmd = self.command_map[line_split[0]](line)
                except KeyError:
                    raise RuntimeError("command {} not recognised by PyFinesse"
                                       .format(line_split[0]))
                self.__parse_command(cmd)
            # TODO: determine what to do in the case of an
            # asterisk node
            if hasattr(obj, "nodes"):
                self.comp_list.append(obj)
        for comp in self.comp_list:
            for connected in self.__find_node_refs(comp):
                if not (isinstance(connected, Detector)
                        and isinstance(comp, Detector)):
                    config.append((comp, connected))
            # find x-axis component and assign
            if comp.name == self.xaxis.comp[0]:
                if self.xaxis.comp[1] is None:
                    self.xaxis.comp[1] = comp
        self.graph = nx.DiGraph(config)
        self.build_split_graph()
        self.matrix = Matrix(self.graph)

    #TODO: Implement xaxis and remove these arguments
    def run(self):
        rhs = np.zeros(len(self.matrix.rhs_key))
        for comp in self.comp_list:
            if isinstance(comp, Input):
                idx = self.matrix.rhs_key.index(comp.nodes[0] + "i") // 2
                rhs[idx] = comp.get_input()
        soln = []
        # TODO: implement xaxis.scale setting
        x_arr = np.linspace(self.xaxis.min, self.xaxis.max, self.xaxis.steps)
        for x in x_arr:
            # TODO: update parameter dependents in matrix
            setattr(self.xaxis.comp[1], self.xaxis.param, x)
            if self.xaxis.param == 'f':
                self.matrix.set_frequency(x)
            soln.append(np.abs(self.matrix.solve(rhs))**2)
        return x_arr, np.array(soln)

    def build_split_graph(self):
        """Splits the graph object on Detectors and
        Beamsplitters, so we have condensable groups.
        """
        # TODO: Probably make a base class for break components, for easy
        # searching
        if self.graph is None:
            return
        self.split_graph = copy.deepcopy(self.graph)
        split_comp_list = self.split_graph.nodes
        for comp in split_comp_list:
            if isinstance(comp, Detector) or isinstance(comp, Beamsplitter):
                neighbors = []
                for node in self.split_graph.neighbors(comp):
                    neighbors.append(node)
                if len(neighbors) >= 2:
                    for n1 in neighbors:
                        for n2 in neighbors:
                            if self.split_graph.has_edge(n1, n2):
                                self.split_graph.remove_edge(n1, n2)
                            if self.split_graph.has_edge(n2, n1):
                                self.split_graph.remove_edge(n2, n1)
                            if self.split_graph.has_edge(n1, comp):
                                self.split_graph.remove_edge(n1, comp)
                            if self.split_graph.has_edge(n2, comp):
                                self.split_graph.remove_edge(n2, comp)
                            if self.split_graph.has_edge(comp, n1):
                                self.split_graph.remove_edge(comp, n1)
                            if self.split_graph.has_edge(comp, n2):
                                self.split_graph.remove_edge(comp, n2)

    def draw(self):
        """Draws the full graph stored in the kat object."""
        nx.draw_spring(self.graph,
                node_size=500,
                with_labels=True,
                font_weight='bold',
                node_color=self.get_color_map())

    def draw_split(self):
        """Draws the split graph stored in the kat object."""
        nx.draw_spring(self.split_graph,
                node_size=500,
                with_labels=True,
                font_weight='bold',
                node_color=self.get_color_map())

    def get_color_map(self):
        """Creates and returns a colormap for the graph."""
        color_map = []
        for node in self.graph:
            if isinstance(node, Space):
                color_map.append('xkcd:stone')
            elif isinstance(node, Input):
                color_map.append('xkcd:salmon')
            elif isinstance(node, Component):
                color_map.append('xkcd:lightblue')
            elif isinstance(node, Detector):
                color_map.append('xkcd:off green')
        return color_map

    def __find_node_refs(self, comp):
        """Finds all the references to the components in self.comp_list
        that are connected to comp, excluding comp itself.

        Parameters
        ----------
        comp : object

            Component to search for connections to.

        comp_list : list[object]

            List of components to search through.

        Returns
        -------
        A list of all components connected to `comp`.
        """
        connected_comps = []
        for node in comp.nodes:
            for other in self.comp_list:
                if other == comp:
                    continue
                if node in other.nodes:
                    connected_comps.append(other)
        return connected_comps

