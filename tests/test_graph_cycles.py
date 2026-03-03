"""Tests for graph cycle detection."""

import pytest
import networkx as nx

from codeatlas.graph.build_graph import GraphData
from codeatlas.graph.analyze_graph import GraphAnalyzer, detect_cycles, analyze_hotspots


class TestCycleDetection:
    """Tests for cycle detection in dependency graphs."""
    
    def test_no_cycles(self):
        """Test detection with no cycles."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "b.py"},
                {"from": "b.py", "to": "c.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        assert len(cycle_data.cycles) == 0
    
    def test_simple_cycle(self):
        """Test detection of a simple cycle."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 2},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "b.py"},
                {"from": "b.py", "to": "a.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        assert len(cycle_data.cycles) == 1
        # Cycle should contain both nodes
        assert set(cycle_data.cycles[0]) == {"a.py", "b.py"}
    
    def test_three_node_cycle(self):
        """Test detection of a three-node cycle."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "b.py"},
                {"from": "b.py", "to": "c.py"},
                {"from": "c.py", "to": "a.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        assert len(cycle_data.cycles) == 1
        assert set(cycle_data.cycles[0]) == {"a.py", "b.py", "c.py"}
    
    def test_self_loop(self):
        """Test detection of self-loop."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 1},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "a.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        # Self-loops should be detected
        assert len(cycle_data.cycles) >= 1
    
    def test_multiple_cycles(self):
        """Test detection of multiple independent cycles."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 4},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
                {"id": "d.py", "loc": 40, "lang": "py"},
            ],
            edges=[
                # First cycle: a -> b -> a
                {"from": "a.py", "to": "b.py"},
                {"from": "b.py", "to": "a.py"},
                # Second cycle: c -> d -> c
                {"from": "c.py", "to": "d.py"},
                {"from": "d.py", "to": "c.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        assert len(cycle_data.cycles) == 2
    
    def test_cycle_with_chain(self):
        """Test detection of cycle with additional chain."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "b.py"},
                {"from": "b.py", "to": "c.py"},
                {"from": "c.py", "to": "a.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        assert len(cycle_data.cycles) == 1
        assert set(cycle_data.cycles[0]) == {"a.py", "b.py", "c.py"}


class TestHotspotAnalysis:
    """Tests for hotspot analysis."""
    
    def test_top_loc(self):
        """Test top files by LOC."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "small.py", "loc": 10, "lang": "py"},
                {"id": "large.py", "loc": 500, "lang": "py"},
                {"id": "medium.py", "loc": 100, "lang": "py"},
            ],
            edges=[],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        hotspot_data = analyzer.analyze_hotspots(top_n=2)
        
        assert hotspot_data.top_loc[0]["id"] == "large.py"
        assert hotspot_data.top_loc[1]["id"] == "medium.py"
    
    def test_top_fan_in(self):
        """Test top files by fan-in."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "c.py"},
                {"from": "b.py", "to": "c.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        hotspot_data = analyzer.analyze_hotspots(top_n=2)
        
        assert hotspot_data.top_fan_in[0]["id"] == "c.py"
        assert hotspot_data.top_fan_in[0]["fan_in"] == 2
    
    def test_top_fan_out(self):
        """Test top files by fan-out."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "b.py"},
                {"from": "a.py", "to": "c.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        hotspot_data = analyzer.analyze_hotspots(top_n=2)
        
        assert hotspot_data.top_fan_out[0]["id"] == "a.py"
        assert hotspot_data.top_fan_out[0]["fan_out"] == 2
    
    def test_core_modules(self):
        """Test core modules detection."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
                {"id": "c.py", "loc": 30, "lang": "py"},
            ],
            edges=[
                {"from": "a.py", "to": "c.py"},
                {"from": "b.py", "to": "c.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        core_modules = analyzer.get_core_modules(top_n=2)
        
        assert core_modules[0]["id"] == "c.py"
        assert core_modules[0]["fan_in"] == 2
    
    def test_god_files(self):
        """Test god file detection."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "large.py", "loc": 500, "lang": "py"},
                {"id": "small.py", "loc": 10, "lang": "py"},
                {"id": "medium.py", "loc": 100, "lang": "py"},
            ],
            edges=[
                {"from": "large.py", "to": "small.py"},
                {"from": "large.py", "to": "medium.py"},
            ],
        )
        
        # Use networkx to add complexity
        g = nx.DiGraph()
        for node in graph_data.nodes:
            g.add_node(node["id"], complexity=50)
        for edge in graph_data.edges:
            g.add_edge(edge["from"], edge["to"])
        
        # Manually add to the analyzer's graph
        analyzer = GraphAnalyzer(graph_data)
        analyzer._graph = g
        
        god_files = analyzer.get_god_files(loc_threshold=300, fan_out_threshold=1)
        
        assert len(god_files) >= 1
        assert god_files[0]["id"] == "large.py"


class TestGraphAnalyzer:
    """Tests for GraphAnalyzer class."""
    
    def test_empty_graph(self):
        """Test analyzer with empty graph."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 0},
            nodes=[],
            edges=[],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        
        cycle_data = analyzer.detect_cycles()
        hotspot_data = analyzer.analyze_hotspots()
        
        assert len(cycle_data.cycles) == 0
        assert len(hotspot_data.top_loc) == 0
    
    def test_deterministic_output(self):
        """Test that output is deterministic (sorted)."""
        graph_data = GraphData(
            meta={"root": "/test", "file_count": 3},
            nodes=[
                {"id": "c.py", "loc": 30, "lang": "py"},
                {"id": "a.py", "loc": 10, "lang": "py"},
                {"id": "b.py", "loc": 20, "lang": "py"},
            ],
            edges=[
                {"from": "c.py", "to": "a.py"},
                {"from": "a.py", "to": "b.py"},
            ],
        )
        
        analyzer = GraphAnalyzer(graph_data)
        cycle_data = analyzer.detect_cycles()
        
        # Nodes should be sorted
        for cycle in cycle_data.cycles:
            assert cycle == sorted(cycle)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
