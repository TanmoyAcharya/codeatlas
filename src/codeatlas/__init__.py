"""CodeAtlas - Architecture Atlas Generator.

A DevTool that scans a local repository and generates an architecture atlas
containing dependency graphs, hotspots, cycles, and more.
"""

__version__ = "0.1.0"
__author__ = "CodeAtlas Team"
__license__ = "MIT"

from codeatlas.cli import app

__all__ = ["app", "__version__"]
