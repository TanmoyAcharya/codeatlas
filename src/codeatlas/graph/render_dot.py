"""Graphviz DOT rendering for codeatlas.

This module provides functionality to render dependency graphs
as Graphviz DOT format for visualization.
"""

import graphviz
from pathlib import Path

from codeatlas.graph.build_graph import GraphData


class DotRenderer:
    """Renders dependency graphs as Graphviz DOT."""
    
    def __init__(self, graph_data: GraphData):
        """Initialize the DOT renderer.
        
        Args:
            graph_data: Graph data to render
        """
        self.graph_data = graph_data
    
    def render(self, output_path: Path | None = None, format: str = "dot") -> str:
        """Render the graph as DOT.
        
        Args:
            output_path: Optional path to save the output
            format: Output format (dot, pdf, svg, png, etc.)
        
        Returns:
            str: DOT representation
        """
        dot = graphviz.Digraph(comment="CodeAtlas Dependency Graph")
        dot.attr(rankdir="LR")  # Left to right layout
        dot.attr("node", fontname="Courier", fontsize="10")
        dot.attr("edge", fontname="Courier", fontsize="8")
        
        # Add nodes
        for node in self.graph_data.nodes:
            node_id = node["id"]
            lang = node.get("lang", "")
            loc = node.get("loc", 0)
            
            # Create label with file name, language, and LOC
            filename = node_id.split("/")[-1]
            label = f"{filename}\\n({lang}, {loc} LOC)"
            
            # Color based on language
            color = self._get_language_color(lang)
            
            dot.node(
                node_id,
                label=label,
                color=color,
                style="filled",
                fillcolor=f"{color}20",
            )
        
        # Add edges
        for edge in self.graph_data.edges:
            dot.edge(
                edge["from"],
                edge["to"],
                label=edge.get("type", "import"),
            )
        
        # Render
        if output_path:
            dot.render(
                filename=output_path.stem,
                directory=output_path.parent,
                format=format,
                cleanup=True,
            )
        
        return dot.source
    
    def render_to_file(self, output_path: Path, format: str = "svg") -> None:
        """Render the graph to a file.
        
        Args:
            output_path: Path to save the output
            format: Output format (svg, pdf, png, etc.)
        """
        # Determine format from extension if not specified
        if format == "svg" and output_path.suffix:
            format = output_path.suffix.lstrip(".")
        
        self.render(output_path, format)
    
    def _get_language_color(self, lang: str) -> str:
        """Get a color for a language.
        
        Args:
            lang: Language identifier
        
        Returns:
            str: Color hex code
        """
        colors = {
            "py": "#3776AB",   # Python blue
            "js": "#F7DF1E",   # JavaScript yellow
            "ts": "#3178C6",   # TypeScript blue
        }
        return colors.get(lang, "#808080")  # Default gray


def render_dot(graph_data: GraphData, output_path: Path | None = None) -> str:
    """Render a dependency graph as DOT.
    
    Args:
        graph_data: Graph data to render
        output_path: Optional path to save the output
    
    Returns:
        str: DOT representation
    """
    renderer = DotRenderer(graph_data)
    return renderer.render(output_path)


def render_to_svg(graph_data: GraphData, output_path: Path) -> None:
    """Render a dependency graph as SVG.
    
    Args:
        graph_data: Graph data to render
        output_path: Path to save the SVG
    """
    renderer = DotRenderer(graph_data)
    renderer.render_to_file(output_path, format="svg")


def render_to_png(graph_data: GraphData, output_path: Path) -> None:
    """Render a dependency graph as PNG.
    
    Args:
        graph_data: Graph data to render
        output_path: Path to save the PNG
    """
    renderer = DotRenderer(graph_data)
    renderer.render_to_file(output_path, format="png")
