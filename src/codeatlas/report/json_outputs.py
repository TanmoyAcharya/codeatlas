"""JSON output generation for codeatlas.

This module provides functionality to serialize analysis results
to JSON format.
"""

import json
from pathlib import Path
from typing import Any

from codeatlas.graph.build_graph import GraphData
from codeatlas.graph.analyze_graph import CycleData, HotspotData


def write_json(data: dict[str, Any], output_path: Path, indent: int = 2) -> None:
    """Write data to a JSON file.
    
    Args:
        data: Data to serialize
        output_path: Path to write the JSON file
        indent: JSON indentation level
    """
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def write_deps_graph(graph_data: GraphData, output_path: Path) -> None:
    """Write dependency graph to JSON.
    
    Args:
        graph_data: Graph data to write
        output_path: Path to write the JSON file
    """
    write_json(graph_data.to_dict(), output_path)


def write_cycles(cycle_data: CycleData, output_path: Path) -> None:
    """Write cycle data to JSON.
    
    Args:
        cycle_data: Cycle data to write
        output_path: Path to write the JSON file
    """
    write_json(cycle_data.to_dict(), output_path)


def write_hotspots(hotspot_data: HotspotData, output_path: Path) -> None:
    """Write hotspot data to JSON.
    
    Args:
        hotspot_data: Hotspot data to write
        output_path: Path to write the JSON file
    """
    write_json(hotspot_data.to_dict(), output_path)


def write_tree(tree: str, output_path: Path) -> None:
    """Write tree to a text file.
    
    Args:
        tree: Tree string to write
        output_path: Path to write the file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(tree)


def write_dot(dot_source: str, output_path: Path) -> None:
    """Write DOT source to a file.
    
    Args:
        dot_source: DOT source code
        output_path: Path to write the file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(dot_source)


def write_outputs(
    graph_data: GraphData,
    cycle_data: CycleData,
    hotspot_data: HotspotData,
    tree: str,
    output_dir: Path,
    graph_format: str = "none",
) -> dict[str, Path]:
    """Write all output files.
    
    Args:
        graph_data: Dependency graph data
        cycle_data: Cycle detection results
        hotspot_data: Hotspot analysis results
        tree: Repository tree string
        output_dir: Output directory
        graph_format: Graph output format ('none', 'dot', 'svg')
    
    Returns:
        dict[str, Path]: Map of output types to their file paths
    """
    output_files: dict[str, Path] = {}
    
    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Write JSON files
    write_deps_graph(graph_data, output_dir / "deps.graph.json")
    output_files["deps_graph"] = output_dir / "deps.graph.json"
    
    write_cycles(cycle_data, output_dir / "cycles.json")
    output_files["cycles"] = output_dir / "cycles.json"
    
    write_hotspots(hotspot_data, output_dir / "hotspots.json")
    output_files["hotspots"] = output_dir / "hotspots.json"
    
    # Write tree.txt
    write_tree(tree, output_dir / "tree.txt")
    output_files["tree"] = output_dir / "tree.txt"
    
    # Write DOT if requested
    if graph_format in ("dot", "svg"):
        from codeatlas.graph.render_dot import DotRenderer
        
        renderer = DotRenderer(graph_data)
        
        # Write DOT file
        dot_source = renderer.render()
        write_dot(dot_source, output_dir / "deps.dot")
        output_files["deps_dot"] = output_dir / "deps.dot"
        
        # Write SVG if requested
        if graph_format == "svg":
            try:
                renderer.render_to_file(output_dir / "deps.svg", format="svg")
                output_files["deps_svg"] = output_dir / "deps.svg"
            except Exception as e:
                # Graphviz might not be installed
                print(f"Warning: Could not generate SVG: {e}")
    
    return output_files
