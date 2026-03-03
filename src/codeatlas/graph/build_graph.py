"""Dependency graph building for codeatlas.

This module provides functionality to:
- Build a dependency graph from scanned files
- Resolve imports to internal file paths
- Create nodes and edges for the graph
"""

import networkx as nx
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from codeatlas.scanner.repo_scan import ScanResult, FileInfo
from codeatlas.parsers.python_imports import PythonImportParser
from codeatlas.parsers.js_imports import JSImportParser


@dataclass
class Node:
    """A node in the dependency graph."""
    id: str  # File path relative to root
    loc: int  # Lines of code
    lang: str  # Language (py, js, ts)
    complexity: int = 0


@dataclass
class Edge:
    """An edge in the dependency graph."""
    from_id: str  # Source file
    to_id: str  # Target file
    type: str = "import"  # Edge type


@dataclass
class GraphData:
    """Complete dependency graph data."""
    meta: dict = field(default_factory=dict)
    nodes: list[dict] = field(default_factory=list)
    edges: list[dict] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "meta": self.meta,
            "nodes": self.nodes,
            "edges": self.edges,
        }


class GraphBuilder:
    """Builds dependency graphs from scanned files."""
    
    def __init__(self, root: Path):
        """Initialize the graph builder.
        
        Args:
            root: Root directory of the repository
        """
        self.root = root.resolve()
        self.python_parser = PythonImportParser(self.root)
        self.js_parser = JSImportParser(self.root)
    
    def build(self, scan_result: ScanResult) -> GraphData:
        """Build a dependency graph from scan results.
        
        Args:
            scan_result: Scan result from RepoScanner
        
        Returns:
            GraphData: Complete graph data
        """
        graph = nx.DiGraph()
        
        # Add nodes
        for file_info in scan_result.files:
            node_id = str(file_info.path).replace("\\", "/")
            
            # Get complexity from parsing
            complexity = 0
            if file_info.language == "py":
                parsed = self.python_parser.parse_file(file_info.absolute_path)
                complexity = parsed.complexity
            elif file_info.language in ("js", "ts"):
                parsed = self.js_parser.parse_file(file_info.absolute_path)
                complexity = parsed.complexity
            
            graph.add_node(
                node_id,
                loc=file_info.loc,
                lang=file_info.language,
                complexity=complexity,
            )
        
        # Add edges
        for file_info in scan_result.files:
            source_id = str(file_info.path).replace("\\", "/")
            
            # Parse imports based on language
            if file_info.language == "py":
                imports = self.python_parser.parse_file(file_info.absolute_path).imports
            elif file_info.language in ("js", "ts"):
                imports = self.js_parser.parse_file(file_info.absolute_path).imports
            else:
                continue
            
            # Resolve each import
            for imp in imports:
                if file_info.language == "py":
                    resolved = self.python_parser.resolve_import(imp, file_info.absolute_path)
                else:
                    resolved = self.js_parser.resolve_import(imp, file_info.absolute_path)
                
                if resolved:
                    # Make it relative to root
                    try:
                        rel_path = resolved.relative_to(self.root)
                        target_id = str(rel_path).replace("\\", "/")
                        
                        # Only add edge if target is in our graph
                        if target_id in graph.nodes:
                            graph.add_edge(source_id, target_id, type="import")
                    except ValueError:
                        # Not internal, skip
                        pass
        
        # Convert to GraphData
        return self._to_graph_data(graph, scan_result)
    
    def _to_graph_data(self, graph: nx.DiGraph, scan_result: ScanResult) -> GraphData:
        """Convert NetworkX graph to GraphData.
        
        Args:
            graph: NetworkX directed graph
            scan_result: Original scan result
        
        Returns:
            GraphData: Serialized graph data
        """
        # Create metadata
        meta = {
            "scanned_at": scan_result.scanned_at,
            "root": str(scan_result.root),
            "languages": scan_result.languages,
            "file_count": scan_result.file_count,
        }
        
        # Create nodes (sorted for deterministic output)
        nodes = []
        for node_id in sorted(graph.nodes):
            data = graph.nodes[node_id]
            nodes.append({
                "id": node_id,
                "loc": data.get("loc", 0),
                "lang": data.get("lang", ""),
            })
        
        # Create edges (sorted for deterministic output)
        edges = []
        for source, target in sorted(graph.edges):
            edges.append({
                "from": source,
                "to": target,
                "type": graph.edges[source, target].get("type", "import"),
            })
        
        return GraphData(
            meta=meta,
            nodes=nodes,
            edges=edges,
        )


def build_graph(scan_result: ScanResult, root: Path | None = None) -> GraphData:
    """Build a dependency graph from scan results.
    
    Args:
        scan_result: Scan result from RepoScanner
        root: Root directory (defaults to scan_result.root)
    
    Returns:
        GraphData: Complete graph data
    """
    root = root or scan_result.root
    builder = GraphBuilder(root)
    return builder.build(scan_result)
