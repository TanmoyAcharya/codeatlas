# CodeAtlas

A DevTool that scans a local repository and generates an architecture "atlas" containing dependency graphs, hotspots, cycles, and more.

## Features

- **Dependency Graph**: Build file-level dependency graphs for Python and JavaScript/TypeScript
- **Hotspot Analysis**: Identify top files by LOC, fan-in, fan-out, and complexity
- **Cycle Detection**: Find circular dependencies using strongly connected components
- **Repository Tree**: Generate a tree view of the repository structure
- **Graphviz Support**: Optional DOT/SVG output for visualization

## Installation

### From Source

```bash
# Clone or download the repository
cd codeatlas

# Install in development mode
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

### Requirements

- Python 3.10+
- typer >= 0.12.0
- networkx >= 3.0
- graphviz (optional, for SVG output)

## Usage

### Basic Usage

Scan the current directory:

```bash
codeatlas build .
```

Scan a specific directory:

```bash
codeatlas build /path/to/repo
```

### Options

```bash
codeatlas build PATH --out OUTDIR --graph [none|dot|svg]
```

- `PATH`: Path to the repository to scan (default: ".")
- `--out`, `-o`: Output directory for the atlas (default: "./codeatlas_out")
- `--graph`, `-g`: Graph output format: "none", "dot", or "svg" (default: "none")
- `--verbose`, `-v`: Enable verbose output

### Examples

```bash
# Basic scan
codeatlas build .

# Scan with DOT output
codeatlas build . --graph dot

# Scan with SVG output (requires graphviz)
codeatlas build . --graph svg

# Scan specific repo with custom output
codeatlas build /path/to/repo --out ./atlas_output --graph svg
```

## Output Files

The atlas the following files in generates the output directory:

### atlas.md

Human-readable summary containing:

- Summary statistics (files scanned, languages, nodes, edges, cycles)
- Language breakdown
- Top files by LOC (Lines of Code)
- Top files by Fan-In (most depended upon)
- Top files by Fan-Out (most dependencies)
- Top files by Complexity
- Entry points detection
- Dependency cycles
- Repository structure tree

### deps.graph.json

File-level dependency graph in JSON format:

```json
{
  "meta": {
    "scanned_at": "2024-01-01T00:00:00.000Z",
    "root": "/path/to/repo",
    "languages": ["py", "js"],
    "file_count": 42
  },
  "nodes": [
    {"id": "src/main.py", "loc": 123, "lang": "py"}
  ],
  "edges": [
    {"from": "src/main.py", "to": "src/utils.py", "type": "import"}
  ]
}
```

### hotspots.json

Analysis of hotspots:

```json
{
  "top_loc": [
    {"id": "src/large_file.py", "loc": 500}
  ],
  "top_fan_in": [
    {"id": "src/core.py", "fan_in": 15}
  ],
  "top_fan_out": [
    {"id": "src/main.py", "fan_out": 20}
  ],
  "top_complexity": [
    {"id": "src/complex.py", "complexity": 45}
  ]
}
```

### cycles.json

Dependency cycles detected via strongly connected components:

```json
{
  "cycles": [
    ["src/a.py", "src/b.py", "src/a.py"],
    ["src/x.js", "src/y.js", "src/z.js", "src/x.js"]
  ]
}
```

### tree.txt

Repository tree structure with ignores applied.

### deps.dot (optional)

Graphviz DOT representation of the dependency graph.

### deps.svg (optional)

SVG visualization of the dependency graph (requires graphviz).

## Analysis Rules

### Lines of Code (LOC)

Count of non-empty, non-whitespace lines in each file.

### Complexity Proxy

- **Python**: Counts keywords: `if`, `for`, `while`, `and`, `or`, `except`, `with`, `elif`
- **JS/TS**: Counts tokens: `if`, `for`, `while`, `switch`, `catch`, `&&`, `||`, `?`

### Entry Points

Detected files matching patterns:
- `main.py`, `app.py`, `__main__.py`, `index.py`, `server.py`
- `index.ts`, `server.ts`, `main.ts`
- `src/main.ts`, `src/index.ts`, `src/server.ts`, `src/app.ts`

### Core Modules

Files with the highest fan-in (most other files depend on them).

### God Files

Large files (>= 300 LOC) with high fan-out (>= 10 dependencies), indicating potential refactoring opportunities.

### Cycles

Strongly connected components (SCCs) with size > 1, plus self-loop edges.

## Graph Resolution

### Python

Maps module imports to internal files by trying:
- `module` → `module_path.py`
- `module` → `module_path/__init__.py`

### JavaScript/TypeScript

For relative imports only:
- `./x` → `x.ts`/`x.tsx`/`x.js`/`x.jsx`/`x/index.ts`, etc.

## Ignored Files

The tool respects `.gitignore` and applies default ignores:

- `.git`, `node_modules`, `dist`, `build`, `.next`, `target`
- `venv`, `.venv`, `__pycache__`, `coverage`
- `*.pyc`, `*.pyo`, `*.egg-info`
- `.DS_Store`, `Thumbs.db`

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=codeatlas
```

### Project Structure

```
codeatlas/
  pyproject.toml
  README.md
  src/codeatlas/
    __init__.py
    cli.py
    config.py
    scanner/
      ignore.py
      repo_scan.py
      language_detect.py
    parsers/
      python_imports.py
      js_imports.py
    graph/
      build_graph.py
      analyze_graph.py
      render_dot.py
    report/
      atlas_md.py
      json_outputs.py
  tests/
    test_python_imports.py
    test_js_imports.py
    test_graph_cycles.py
```

## License

MIT License
