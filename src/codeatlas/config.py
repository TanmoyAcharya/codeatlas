"""Configuration defaults for codeatlas.

This module provides default configuration values including:
- Default ignore patterns (similar to .gitignore defaults)
- File extensions for supported languages
- Entry point detection patterns
"""

from pathlib import Path
from typing import FrozenSet

# Default ignore patterns - these are always applied in addition to .gitignore
DEFAULT_IGNORES: FrozenSet[str] = frozenset({
    ".git",
    "node_modules",
    "dist",
    "build",
    ".next",
    "target",
    "venv",
    ".venv",
    "__pycache__",
    "coverage",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "venv38",
    "env",
    ".env",
    ".venv",
    "*.pyc",
    "*.pyo",
    "*.egg-info",
    ".eggs",
    "*.so",
    "*.dll",
    "*.dylib",
    ".DS_Store",
    "Thumbs.db",
})

# File extensions for supported languages
PYTHON_EXTENSIONS: FrozenSet[str] = frozenset({".py", ".pyi"})
JS_TS_EXTENSIONS: FrozenSet[str] = frozenset({".js", ".jsx", ".ts", ".tsx", ".mjs", ".mts"})

# Supported languages map
SUPPORTED_LANGUAGES: FrozenSet[str] = frozenset({"py", "js", "ts"})

# Entry point file patterns (relative paths from repo root)
ENTRY_POINT_PATTERNS: tuple = (
    "main.py",
    "app.py",
    "__main__.py",
    "index.py",
    "server.py",
    "index.ts",
    "server.ts",
    "main.ts",
    "src/main.ts",
    "src/index.ts",
    "src/server.ts",
    "src/app.ts",
    "src/main.js",
    "src/index.js",
    "apps/main.ts",
    "apps/index.ts",
    "packages/*/src/index.ts",
)

# Complexity keywords for Python
PYTHON_COMPLEXITY_KEYWORDS: FrozenSet[str] = frozenset({
    "if", "elif", "else",  # conditionals
    "for", "while",  # loops
    "and", "or",  # logical operators (in boolean context)
    "except", "finally",  # exception handling
    "with",  # context managers
})

# Complexity tokens for JS/TS
JS_TS_COMPLEXITY_TOKENS: FrozenSet[str] = frozenset({
    "if", "else",  # conditionals
    "for", "while", "do",  # loops
    "switch", "case",  # switch statements
    "catch",  # exception handling
    "&&", "||",  # logical operators
    "?", ":",  # ternary operator (approximated)
})

# Output file names
OUTPUT_FILES = {
    "atlas_md": "atlas.md",
    "deps_graph": "deps.graph.json",
    "hotspots": "hotspots.json",
    "cycles": "cycles.json",
    "tree_txt": "tree.txt",
    "deps_dot": "deps.dot",
    "deps_svg": "deps.svg",
}


def get_default_outdir() -> Path:
    """Get the default output directory path.
    
    Returns:
        Path: Default output directory (./codeatlas_out)
    """
    return Path("./codeatlas_out")


def get_language_by_extension(ext: str) -> str | None:
    """Get language identifier by file extension.
    
    Args:
        ext: File extension (e.g., '.py', '.ts')
    
    Returns:
        Language identifier ('py', 'js', 'ts') or None if unsupported
    """
    ext_lower = ext.lower()
    if ext_lower in PYTHON_EXTENSIONS:
        return "py"
    elif ext_lower in JS_TS_EXTENSIONS:
        # Distinguish between JS and TS
        if ext_lower in {".ts", ".tsx", ".mts"}:
            return "ts"
        else:
            return "js"
    return None


def is_supported_file(path: Path) -> bool:
    """Check if a file is supported based on its extension.
    
    Args:
        path: Path to the file
    
    Returns:
        bool: True if the file is supported
    """
    ext = path.suffix.lower()
    return ext in PYTHON_EXTENSIONS or ext in JS_TS_EXTENSIONS
