"""Graph analysis for codeatlas.

This module provides functionality to:
- Detect cycles using strongly connected components
- Identify hotspots (top files by LOC, fan-in, fan-out, complexity)
- Analyze the dependency graph
"""

import networkx as nx
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from codeatlas.graph.build_graph import GraphData


@dataclass
class CycleData:
    """Cycle detection results."""
    cycles: list[list[str]]
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {"cycles": self.cycles}


@dataclass
class HotspotData:
    """Hotspot analysis results."""
    top_loc: list[dict[str, Any]]
    top_fan_in: list[dict[str, Any]]
    top_fan_out: list[dict[str, Any]]
    top_complexity: list[dict[str, Any]]
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "top_loc": self.top_loc,
            "top_fan_in": self.top_fan_in,
            "top_fan_out": self.top_fan_out,
            "top_complexity": self.top_complexity,
        }


class GraphAnalyzer:
    """Analyzes dependency graphs."""
    
    def __init__(self, graph_data: GraphData):
        """Initialize the analyzer.
        
        Args:
            graph_data: Graph data to analyze
        """
        self.graph_data = graph_data
        self._graph: nx.DiGraph | None = None
    
    @property
    def graph(self) -> nx.DiGraph:
        """Get or build the NetworkX graph."""
        if self._graph is None:
            self._graph = self._build_graph()
        return self._graph
    
    def _build_graph(self) -> nx.DiGraph:
        """Build a NetworkX graph from GraphData.
        
        Returns:
            nx.DiGraph: NetworkX directed graph
        """
        g = nx.DiGraph()
        
        # Add nodes
        for node in self.graph_data.nodes:
            g.add_node(
                node["id"],
                loc=node.get("loc", 0),
                lang=node.get("lang", ""),
            )
        
        # Add edges
        for edge in self.graph_data.edges:
            g.add_edge(
                edge["from"],
                edge["to"],
                type=edge.get("type", "import"),
            )
        
        return g
    
    def detect_cycles(self) -> CycleData:
        """Detect cycles in the dependency graph.
        
        Uses Tarjan's algorithm for strongly connected components.
        
        Returns:
            CycleData: List of cycles (SCCs with size > 1)
        """
        cycles: list[list[str]] = []
        
        # Find strongly connected components
        sccs = list(nx.strongly_connected_components(self.graph))
        
        # Filter to cycles (SCCs with more than one node, or self-loops)
        for scc in sccs:
            scc_list = sorted(scc)
            
            # More than one node = cycle
            if len(scc_list) > 1:
                cycles.append(scc_list)
            # Self-loop (single node with edge to itself)
            elif len(scc_list) == 1:
                node = scc_list[0]
                if self.graph.has_edge(node, node):
                    cycles.append([node])
        
        # Sort cycles for deterministic output
        cycles.sort(key=lambda c: (len(c), c))
        
        return CycleData(cycles=cycles)
    
    def analyze_hotspots(self, top_n: int = 10) -> HotspotData:
        """Analyze hotspots in the dependency graph.
        
        Identifies:
        - Top files by LOC (lines of code)
        - Top files by fan-in (incoming dependencies)
        - Top files by fan-out (outgoing dependencies)
        - Top files by complexity
        
        Args:
            top_n: Number of top files to return for each category
        
        Returns:
            HotspotData: Hotspot analysis results
        """
        # Top by LOC
        top_loc = sorted(
            self.graph_data.nodes,
            key=lambda n: n.get("loc", 0),
            reverse=True,
        )[:top_n]
        
        # Top by fan-in (in-degree)
        in_degrees = dict(self.graph.in_degree())
        top_fan_in = sorted(
            self.graph_data.nodes,
            key=lambda n: in_degrees.get(n["id"], 0),
            reverse=True,
        )[:top_n]
        
        # Add fan-in count to each node
        for node in top_fan_in:
            node["fan_in"] = in_degrees.get(node["id"], 0)
        
        # Top by fan-out (out-degree)
        out_degrees = dict(self.graph.out_degree())
        top_fan_out = sorted(
            self.graph_data.nodes,
            key=lambda n: out_degrees.get(n["id"], 0),
            reverse=True,
        )[:top_n]
        
        # Add fan-out count to each node
        for node in top_fan_out:
            node["fan_out"] = out_degrees.get(node["id"], 0)
        
        # Top by complexity (from node attributes)
        # We need to get complexity from the original nodes
        node_complexity = {}
        for node in self.graph_data.nodes:
            node_data = self.graph.nodes.get(node["id"], {})
            node_complexity[node["id"]] = node_data.get("complexity", 0)
        
        top_complexity = sorted(
            self.graph_data.nodes,
            key=lambda n: node_complexity.get(n["id"], 0),
            reverse=True,
        )[:top_n]
        
        # Add complexity to each node
        for node in top_complexity:
            node["complexity"] = node_complexity.get(node["id"], 0)
        
        return HotspotData(
            top_loc=[{"id": n["id"], "loc": n.get("loc", 0)} for n in top_loc],
            top_fan_in=[{"id": n["id"], "fan_in": n.get("fan_in", 0)} for n in top_fan_in],
            top_fan_out=[{"id": n["id"], "fan_out": n.get("fan_out", 0)} for n in top_fan_out],
            top_complexity=[{"id": n["id"], "complexity": n.get("complexity", 0)} for n in top_complexity],
        )
    
    def get_core_modules(self, top_n: int = 5) -> list[dict[str, Any]]:
        """Get core modules (highest fan-in).
        
        Core modules are those that are depended upon by many other modules.
        
        Args:
            top_n: Number of core modules to return
        
        Returns:
            list[dict]: Core modules with their fan-in counts
        """
        in_degrees = dict(self.graph.in_degree())
        
        core_modules = sorted(
            self.graph_data.nodes,
            key=lambda n: in_degrees.get(n["id"], 0),
            reverse=True,
        )[:top_n]
        
        return [
            {
                "id": n["id"],
                "fan_in": in_degrees.get(n["id"], 0),
                "loc": n.get("loc", 0),
            }
            for n in core_modules
        ]
    
    def get_god_files(self, loc_threshold: int = 300, fan_out_threshold: int = 10) -> list[dict[str, Any]]:
        """Identify "god files" (high LOC and high fan-out).
        
        God files are large files that depend on many other files,
        often indicating potential refactoring opportunities.
        
        Args:
            loc_threshold: Minimum LOC to be considered a god file
            fan_out_threshold: Minimum fan-out to be considered a god file
        
        Returns:
            list[dict]: God files with their metrics
        """
        out_degrees = dict(self.graph.out_degree())
        
        god_files = []
        for node in self.graph_data.nodes:
            loc = node.get("loc", 0)
            fan_out = out_degrees.get(node["id"], 0)
            
            if loc >= loc_threshold and fan_out >= fan_out_threshold:
                god_files.append({
                    "id": node["id"],
                    "loc": loc,
                    "fan_out": fan_out,
                })
        
        # Sort by a combination of LOC and fan-out
        god_files.sort(key=lambda f: (f["loc"] + f["fan_out"] * 10), reverse=True)
        
        return god_files


def analyze_graph(graph_data: GraphData) -> tuple[CycleData, HotspotData]:
    """Analyze a dependency graph.
    
    Args:
        graph_data: Graph data to analyze
    
    Returns:
        tuple[CycleData, HotspotData]: Cycle detection and hotspot analysis
    """
    analyzer = GraphAnalyzer(graph_data)
    cycles = analyzer.detect_cycles()
    hotspots = analyzer.analyze_hotspots()
    return cycles, hotspots


def detect_cycles(graph_data: GraphData) -> CycleData:
    """Detect cycles in a dependency graph.
    
    Args:
        graph_data: Graph data
    
    Returns:
        CycleData: Cycle detection results
    """
    analyzer = GraphAnalyzer(graph_data)
    return analyzer.detect_cycles()


def analyze_hotspots(graph_data: GraphData, top_n: int = 10) -> HotspotData:
    """Analyze hotspots in a dependency graph.
    
    Args:
        graph_data: Graph data
        top_n: Number of top files per category
    
    Returns:
        HotspotData: Hotspot analysis results
    """
    analyzer = GraphAnalyzer(graph_data)
    return analyzer.analyze_hotspots(top_n)
