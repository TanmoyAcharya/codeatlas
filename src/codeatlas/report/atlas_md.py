"""Atlas Markdown report generation for codeatlas.

This module provides functionality to generate a human-readable
markdown summary of the repository architecture.
"""

from pathlib import Path

from codeatlas.graph.build_graph import GraphData
from codeatlas.graph.analyze_graph import CycleData, HotspotData
from codeatlas.scanner.repo_scan import ScanResult


class AtlasMarkdownGenerator:
    """Generates the atlas.md summary."""
    
    def __init__(
        self,
        scan_result: ScanResult,
        graph_data: GraphData,
        cycle_data: CycleData,
        hotspot_data: HotspotData,
        tree: str,
    ):
        """Initialize the generator.
        
        Args:
            scan_result: Scan result from RepoScanner
            graph_data: Dependency graph data
            cycle_data: Cycle detection results
            hotspot_data: Hotspot analysis results
            tree: Repository tree string
        """
        self.scan_result = scan_result
        self.graph_data = graph_data
        self.cycle_data = cycle_data
        self.hotspot_data = hotspot_data
        self.tree = tree
    
    def generate(self) -> str:
        """Generate the markdown report.
        
        Returns:
            str: Markdown report content
        """
        lines = []
        
        # Header
        lines.append("# CodeAtlas Architecture Report")
        lines.append("")
        lines.append(f"**Scanned:** {self.scan_result.scanned_at}")
        lines.append(f"**Root:** `{self.scan_result.root}`")
        lines.append("")
        
        # Summary
        lines.append("## Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Files Scanned | {self.scan_result.file_count} |")
        lines.append(f"| Languages | {', '.join(self.scan_result.languages)} |")
        lines.append(f"| Nodes (Files) | {len(self.graph_data.nodes)} |")
        lines.append(f"| Edges (Dependencies) | {len(self.graph_data.edges)} |")
        lines.append(f"| Cycles Detected | {len(self.cycle_data.cycles)} |")
        
        if self.scan_result.entry_points:
            lines.append(f"| Entry Points | {len(self.scan_result.entry_points)} |")
        
        lines.append("")
        
        # Language breakdown
        if self.scan_result.language_stats:
            lines.append("## Language Breakdown")
            lines.append("")
            for lang, count in sorted(self.scan_result.language_stats.items()):
                lines.append(f"- **{lang.upper()}**: {count} files")
            lines.append("")
        
        # Hotspots - Top by LOC
        if self.hotspot_data.top_loc:
            lines.append("## Top Files by LOC (Lines of Code)")
            lines.append("")
            lines.append("| File | LOC |")
            lines.append("|------|-----|")
            for item in self.hotspot_data.top_loc[:10]:
                lines.append(f"| `{item['id']}` | {item['loc']} |")
            lines.append("")
        
        # Hotspots - Top by Fan-In
        if self.hotspot_data.top_fan_in:
            lines.append("## Top Files by Fan-In (Most Depended Upon)")
            lines.append("")
            lines.append("| File | Fan-In |")
            lines.append("|------|--------|")
            for item in self.hotspot_data.top_fan_in[:10]:
                lines.append(f"| `{item['id']}` | {item['fan_in']} |")
            lines.append("")
        
        # Hotspots - Top by Fan-Out
        if self.hotspot_data.top_fan_out:
            lines.append("## Top Files by Fan-Out (Most Dependencies)")
            lines.append("")
            lines.append("| File | Fan-Out |")
            lines.append("|------|---------|")
            for item in self.hotspot_data.top_fan_out[:10]:
                lines.append(f"| `{item['id']}` | {item['fan_out']} |")
            lines.append("")
        
        # Hotspots - Top by Complexity
        if self.hotspot_data.top_complexity:
            lines.append("## Top Files by Complexity")
            lines.append("")
            lines.append("| File | Complexity |")
            lines.append("|------|------------|")
            for item in self.hotspot_data.top_complexity[:10]:
                lines.append(f"| `{item['id']}` | {item['complexity']} |")
            lines.append("")
        
        # Entry Points
        if self.scan_result.entry_points:
            lines.append("## Entry Points")
            lines.append("")
            lines.append("Detected entry points:")
            lines.append("")
            for ep in self.scan_result.entry_points:
                lines.append(f"- `{ep}`")
            lines.append("")
        
        # Cycles
        if self.cycle_data.cycles:
            lines.append("## Dependency Cycles")
            lines.append("")
            lines.append(f"Found **{len(self.cycle_data.cycles)}** cycles:")
            lines.append("")
            for i, cycle in enumerate(self.cycle_data.cycles, 1):
                cycle_str = " → ".join(f"`{c}`" for c in cycle)
                lines.append(f"{i}. {cycle_str}")
            lines.append("")
            lines.append("> **Note:** Circular dependencies can make code harder to test and maintain.")
            lines.append("")
        else:
            lines.append("## Dependency Cycles")
            lines.append("")
            lines.append("No dependency cycles detected. Good job!")
            lines.append("")
        
        # File Tree
        lines.append("## Repository Structure")
        lines.append("")
        lines.append("```")
        lines.append(self.tree)
        lines.append("```")
        lines.append("")
        
        # Footer
        lines.append("---")
        lines.append("*Generated by CodeAtlas*")
        
        return "\n".join(lines)


def generate_atlas_md(
    scan_result: ScanResult,
    graph_data: GraphData,
    cycle_data: CycleData,
    hotspot_data: HotspotData,
    tree: str,
) -> str:
    """Generate the atlas.md markdown report.
    
    Args:
        scan_result: Scan result from RepoScanner
        graph_data: Dependency graph data
        cycle_data: Cycle detection results
        hotspot_data: Hotspot analysis results
        tree: Repository tree string
    
    Returns:
        str: Markdown report content
    """
    generator = AtlasMarkdownGenerator(
        scan_result, graph_data, cycle_data, hotspot_data, tree
    )
    return generator.generate()
