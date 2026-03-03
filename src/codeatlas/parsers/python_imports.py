"""Python import parser using AST.

This module provides functionality to parse Python files and extract
import statements using the built-in AST module.
"""

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from codeatlas.config import PYTHON_COMPLEXITY_KEYWORDS


@dataclass
class ImportInfo:
    """Information about an import statement."""
    module: str  # The imported module name
    names: list[str]  # Imported names (for from ... import)
    is_from: bool  # True if from ... import
    is_relative: bool  # True if relative import
    level: int  # Relative import level (0 = absolute)


@dataclass
class PythonFileInfo:
    """Information about a Python file."""
    path: Path
    imports: list[ImportInfo] = None
    loc: int = 0
    complexity: int = 0
    
    def __post_init__(self):
        if self.imports is None:
            self.imports = []


class PythonImportParser:
    """Parses Python files to extract import statements."""
    
    def __init__(self, root: Path):
        """Initialize the parser.
        
        Args:
            root: Root directory of the repository
        """
        self.root = root.resolve()
    
    def parse_file(self, path: Path) -> PythonFileInfo:
        """Parse a Python file and extract imports.
        
        Args:
            path: Path to the Python file
        
        Returns:
            PythonFileInfo: Parsed information
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                source = f.read()
        except (IOError, OSError, UnicodeDecodeError):
            return PythonFileInfo(path=path)
        
        # Count LOC (non-empty, non-whitespace lines)
        loc = sum(1 for line in source.split("\n") if line.strip())
        
        # Calculate complexity
        complexity = self._calculate_complexity(source)
        
        # Parse imports
        imports = self._parse_imports(source)
        
        return PythonFileInfo(
            path=path,
            imports=imports,
            loc=loc,
            complexity=complexity,
        )
    
    def _calculate_complexity(self, source: str) -> int:
        """Calculate a simple complexity proxy for a Python file.
        
        Counts keywords: if, for, while, and, or, except, with, elif
        
        Args:
            source: Python source code
        
        Returns:
            int: Complexity score
        """
        # Use AST to get a more accurate count
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return 0
        
        complexity = 0
        
        for node in ast.walk(tree):
            # Count specific node types as complexity indicators
            if isinstance(node, (ast.If, ast.For, ast.While, ast.With)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                # and/or operations
                complexity += len(node.values)
            elif isinstance(node, ast.ExceptHandler):
                complexity += 1
            elif isinstance(node, ast.IfExp):  # ternary
                complexity += 1
        
        return complexity
    
    def _parse_imports(self, source: str) -> list[ImportInfo]:
        """Parse import statements from source code.
        
        Args:
            source: Python source code
        
        Returns:
            list[ImportInfo]: List of imports
        """
        imports = []
        
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return imports
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(ImportInfo(
                        module=alias.name,
                        names=[alias.asname or alias.name] if alias.name else [],
                        is_from=False,
                        is_relative=False,
                        level=0,
                    ))
            
            elif isinstance(node, ast.ImportFrom):
                # Determine if relative
                module = node.module or ""
                is_relative = node.level > 0
                
                names = []
                for alias in node.names:
                    names.append(alias.asname or alias.name)
                
                imports.append(ImportInfo(
                    module=module,
                    names=names,
                    is_from=True,
                    is_relative=is_relative,
                    level=node.level,
                ))
        
        return imports
    
    def resolve_import(
        self,
        import_info: ImportInfo,
        source_file: Path
    ) -> Path | None:
        """Resolve an import to an internal file path.
        
        Args:
            import_info: Import information
            source_file: The file containing the import
        
        Returns:
            Path: Resolved file path, or None if external/unresolvable
        """
        # Handle relative imports
        if import_info.is_relative:
            return self._resolve_relative_import(import_info, source_file)
        
        # Handle absolute imports - try to map to internal files
        return self._resolve_absolute_import(import_info, source_file)
    
    def _resolve_relative_import(
        self,
        import_info: ImportInfo,
        source_file: Path
    ) -> Path | None:
        """Resolve a relative import to a file path.
        
        Args:
            import_info: Import information
            source_file: The file containing the import
        
        Returns:
            Path: Resolved file path, or None if not found
        """
        # Get the directory of the source file
        source_dir = source_file.parent
        
        # Navigate up based on level
        current_dir = source_dir
        for _ in range(import_info.level - 1):
            current_dir = current_dir.parent
        
        # Build the module path
        if import_info.module:
            module_path = import_info.module.replace(".", "/")
        else:
            module_path = ""
        
        target_dir = current_dir / module_path
        
        # Try different file extensions
        for ext in [".py", "/__init__.py"]:
            # Direct file
            test_path = target_dir.with_suffix(ext) if not module_path.endswith("/") else target_dir / "__init__.py"
            if test_path.exists() and self._is_internal(test_path):
                return test_path
            
            # With index
            if test_path.exists() and test_path.is_dir():
                index_path = test_path / "__init__.py"
                if index_path.exists():
                    return index_path
        
        return None
    
    def _resolve_absolute_import(
        self,
        import_info: ImportInfo,
        source_file: Path
    ) -> Path | None:
        """Resolve an absolute import to an internal file path.
        
        Args:
            import_info: Import information
            source_file: The file containing the import
        
        Returns:
            Path: Resolved file path, or None if not found
        """
        module = import_info.module
        
        if not module:
            return None
        
        # Convert module to file path
        module_path = module.replace(".", "/")
        
        # Try to find the file in the repo
        # First try: module.py
        test_path = self.root / f"{module_path}.py"
        if test_path.exists() and self._is_internal(test_path):
            return test_path
        
        # Second try: module/__init__.py
        test_path = self.root / module_path / "__init__.py"
        if test_path.exists() and self._is_internal(test_path):
            return test_path
        
        # Third try: look in source file's directory and parent directories
        source_dir = source_file.parent
        for _ in range(5):  # Look up to 5 levels
            test_path = source_dir / f"{module_path}.py"
            if test_path.exists() and self._is_internal(test_path):
                return test_path
            
            test_path = source_dir / module_path / "__init__.py"
            if test_path.exists() and self._is_internal(test_path):
                return test_path
            
            if source_dir.parent == source_dir:
                break
            source_dir = source_dir.parent
        
        return None
    
    def _is_internal(self, path: Path) -> bool:
        """Check if a path is internal to the repo.
        
        Args:
            path: Path to check
        
        Returns:
            bool: True if internal
        """
        try:
            path.resolve().relative_to(self.root)
            return True
        except ValueError:
            return False


def parse_python_file(root: Path, file_path: Path) -> PythonFileInfo:
    """Parse a Python file and extract imports.
    
    Args:
        root: Root directory of the repository
        file_path: Path to the Python file
    
    Returns:
        PythonFileInfo: Parsed information
    """
    parser = PythonImportParser(root)
    return parser.parse_file(file_path)


def get_imports(root: Path, file_path: Path) -> list[ImportInfo]:
    """Get imports from a Python file.
    
    Args:
        root: Root directory of the repository
        file_path: Path to the Python file
    
    Returns:
        list[ImportInfo]: List of imports
    """
    parser = PythonImportParser(root)
    file_info = parser.parse_file(file_path)
    return file_info.imports
