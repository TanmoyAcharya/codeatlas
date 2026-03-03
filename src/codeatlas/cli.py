"""CLI for codeatlas - Architecture Atlas Generator.

This module provides the command-line interface for the codeatlas tool.
"""

import sys
from pathlib import Path

import typer

from codeatlas.scanner.repo_scan import scan_repository, generate_tree
from codeatlas.graph.build_graph import build_graph
from codeatlas.graph.analyze_graph import analyze_graph
from codeatlas.report.atlas_md import generate_atlas_md
from codeatlas.report.json_outputs import write_outputs

# Create Typer app
app = typer.Typer(
    name="codeatlas",
    help="Generate an architecture atlas for your codebase",
    add_completion=False,
)


@app.command()
def build(
    path: Path = typer.Argument(
        ".",
        help="Path to the repository to scan",
        exists=True,
        file_okay=False,
        dir_okay=True,
    ),
    out: Path = typer.Option(
        "./codeatlas_out",
        "--out",
        "-o",
        help="Output directory for the atlas",
        file_okay=False,
        dir_okay=True,
    ),
    graph: str = typer.Option(
        "none",
        "--graph",
        "-g",
        help="Graph output format: none, dot, or svg",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose output",
    ),
) -> None:
    """Build an architecture atlas for a repository.
    
    This command scans the specified repository and generates:
    - atlas.md: Human-readable summary
    - deps.graph.json: File-level dependency graph
    - hotspots.json: Top files by LOC, fan-in, fan-out, complexity
    - cycles.json: Dependency cycles
    - tree.txt: Repository tree
    
    Example:
    
        codeatlas build /path/to/repo --out ./atlas --graph svg
    """
    # Validate graph option
    if graph not in ("none", "dot", "svg"):
        typer.echo(
            f"Error: Invalid graph format '{graph}'. Must be 'none', 'dot', or 'svg'.",
            err=True,
        )
        raise typer.Exit(code=1)
    
    try:
        # Step 1: Scan the repository
        if verbose:
            typer.echo(f"Scanning repository: {path}")
        
        scan_result = scan_repository(path)
        
        if verbose:
            typer.echo(f"Found {scan_result.file_count} files")
        
        # Step 2: Build the dependency graph
        if verbose:
            typer.echo("Building dependency graph...")
        
        graph_data = build_graph(scan_result)
        
        if verbose:
            typer.echo(f"Graph has {len(graph_data.nodes)} nodes and {len(graph_data.edges)} edges")
        
        # Step 3: Analyze the graph
        if verbose:
            typer.echo("Analyzing graph...")
        
        cycle_data, hotspot_data = analyze_graph(graph_data)
        
        if verbose:
            typer.echo(f"Found {len(cycle_data.cycles)} cycles")
        
        # Step 4: Generate tree
        if verbose:
            typer.echo("Generating repository tree...")
        
        tree = generate_tree(path)
        
        # Step 5: Generate markdown report
        if verbose:
            typer.echo("Generating markdown report...")
        
        atlas_md = generate_atlas_md(
            scan_result, graph_data, cycle_data, hotspot_data, tree
        )
        
        # Step 6: Write all output files
        if verbose:
            typer.echo(f"Writing output to: {out}")
        
        output_files = write_outputs(
            graph_data, cycle_data, hotspot_data, tree, out, graph
        )
        
        # Write atlas.md
        atlas_path = out / "atlas.md"
        with open(atlas_path, "w", encoding="utf-8") as f:
            f.write(atlas_md)
        
        # Print summary
        _print_summary(
            scan_result=scan_result,
            graph_data=graph_data,
            cycle_data=cycle_data,
            output_dir=out,
        )
        
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        raise typer.Exit(code=1)


def _print_summary(
    scan_result,
    graph_data,
    cycle_data,
    output_dir: Path,
) -> None:
    """Print a concise summary of the scan."""
    typer.echo("")
    typer.echo("=" * 50)
    typer.echo("CodeAtlas Scan Complete")
    typer.echo("=" * 50)
    typer.echo(f"Files scanned:    {scan_result.file_count}")
    typer.echo(f"Nodes:             {len(graph_data.nodes)}")
    typer.echo(f"Edges:             {len(graph_data.edges)}")
    typer.echo(f"Cycles:            {len(cycle_data.cycles)}")
    typer.echo(f"Output directory:  {output_dir}")
    typer.echo("=" * 50)


@app.command()
def version() -> None:
    """Show the version of codeatlas."""
    from codeatlas import __version__
    typer.echo(f"codeatlas version {__version__}")


if __name__ == "__main__":
    app()
