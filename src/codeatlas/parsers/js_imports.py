"""JavaScript/TypeScript import parser using regex.

This module provides functionality to parse JS/TS files and extract
import statements using regex patterns (MVP approach).
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from codeatlas.config import JS_TS_COMPLEXITY_TOKENS


# Simpler regex patterns - each pattern handles specific cases
# Order matters: more specific patterns first

# ES6 default/named import: import x from 'x'
ES6_IMPORT_RE = re.compile(
    r"import\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s+from\s+['\"]([^'\"]+)['\"]"
)

# ES6 named imports: import { x, y } from 'x'
ES6_NAMED_IMPORT_RE = re.compile(
    r"import\s+\{([^}]+)\}\s+from\s+['\"]([^'\"]+)['\"]"
)

# ES6 namespace import: import * as x from 'x'
ES6_NAMESPACE_RE = re.compile(
    r"import\s+\*\s+as\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s+from\s+['\"]([^'\"]+)['\"]"
)

# ES6 default + named: import x, { y } from 'x'
ES6_DEFAULT_NAMED_RE = re.compile(
    r"import\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*,\s*\{([^}]+)\}\s+from\s+['\"]([^'\"]+)['\"]"
)

# Side-effect import: import 'x' or import "x"
SIDE_EFFECT_RE = re.compile(
    r"^import\s+['\"]([^'\"]+)['\"]"
)

# CommonJS require: const x = require('x')
CJS_REQUIRE_RE = re.compile(
    r"(?:const|let|var)?\s*\{?([^}=,]+)\}?\s*=\s*require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)"
)

# Dynamic import: import('x')
DYNAMIC_IMPORT_RE = re.compile(
    r"import\s*\(\s*['\"]([^'\"]+)['\"]\s*\)"
)


# Export patterns (to understand what's being exported)
EXPORT_PATTERNS = [
    # export default x
    re.compile(
        r"export\s+default\s+([a-zA-Z_$][a-zA-Z0-9_$]*)",
        re.MULTILINE
    ),
    # export { x, y }
    re.compile(
        r"export\s+\{([^}]*)\}",
        re.MULTILINE
    ),
    # export const/let/var/function/class
    re.compile(
        r"export\s+(?:const|let|var|function|class)\s+([a-zA-Z_$][a-zA-Z0-9_$]*)",
        re.MULTILINE
    ),
]


@dataclass
class ImportInfo:
    """Information about an import statement."""
    module: str  # The imported module name
    import_type: str  # 'es6', 'cjs', 'dynamic'
    is_relative: bool  # True if relative import (starts with . or ..)
    names: list[str] = None  # Imported names
    
    def __post_init__(self):
        if self.names is None:
            self.names = []


@dataclass
class JSFileInfo:
    """Information about a JavaScript/TypeScript file."""
    path: Path
    imports: list[ImportInfo] = None
    exports: list[str] = None
    loc: int = 0
    complexity: int = 0
    
    def __post_init__(self):
        if self.imports is None:
            self.imports = []
        if self.exports is None:
            self.exports = []


class JSImportParser:
    """Parses JS/TS files to extract import statements."""
    
    def __init__(self, root: Path):
        """Initialize the parser.
        
        Args:
            root: Root directory of the repository
        """
        self.root = root.resolve()
    
    def parse_file(self, path: Path) -> JSFileInfo:
        """Parse a JS/TS file and extract imports.
        
        Args:
            path: Path to the JS/TS file
        
        Returns:
            JSFileInfo: Parsed information
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                source = f.read()
        except (IOError, OSError, UnicodeDecodeError):
            return JSFileInfo(path=path)
        
        # Count LOC (non-empty, non-whitespace lines)
        loc = sum(1 for line in source.split("\n") if line.strip())
        
        # Calculate complexity
        complexity = self._calculate_complexity(source)
        
        # Parse imports
        imports = self._parse_imports(source)
        
        # Parse exports
        exports = self._parse_exports(source)
        
        return JSFileInfo(
            path=path,
            imports=imports,
            exports=exports,
            loc=loc,
            complexity=complexity,
        )
    
    def _calculate_complexity(self, source: str) -> int:
        """Calculate a simple complexity proxy for JS/TS.
        
        Counts tokens: if, for, while, switch, catch, &&, ||, ?:
        
        Args:
            source: JS/TS source code
        
        Returns:
            int: Complexity score
        """
        complexity = 0
        
        # Count keywords
        keywords = ["if", "else", "for", "while", "do", "switch", "case", "catch", "finally"]
        for keyword in keywords:
            complexity += len(re.findall(rf"\b{keyword}\b", source))
        
        # Count && and ||
        complexity += len(re.findall(r"&&", source))
        complexity += len(re.findall(r"\|\|", source))
        
        # Count ternary operators (? :)
        complexity += len(re.findall(r"\?", source))
        
        return complexity
    
    def _parse_imports(self, source: str) -> list[ImportInfo]:
        """Parse import statements from source code.
        
        Args:
            source: JS/TS source code
        
        Returns:
            list[ImportInfo]: List of imports
        """
        imports = []
        
        # Try each pattern
        # Default import: import x from 'y'
        for match in ES6_IMPORT_RE.finditer(source):
            module = match.group(2)
            is_relative = module.startswith(".") or module.startswith("/")
            imports.append(ImportInfo(
                module=module,
                import_type="es6",
                is_relative=is_relative,
                names=[match.group(1)],
            ))
        
        # Named imports: import { x, y } from 'z'
        for match in ES6_NAMED_IMPORT_RE.finditer(source):
            module = match.group(2)
            is_relative = module.startswith(".") or module.startswith("/")
            names = [n.strip() for n in match.group(1).split(",")]
            imports.append(ImportInfo(
                module=module,
                import_type="es6",
                is_relative=is_relative,
                names=names,
            ))
        
        # Namespace imports: import * as x from 'y'
        for match in ES6_NAMESPACE_RE.finditer(source):
            module = match.group(2)
            is_relative = module.startswith(".") or module.startswith("/")
            imports.append(ImportInfo(
                module=module,
                import_type="es6",
                is_relative=is_relative,
                names=[f"* as {match.group(1)}"],
            ))
        
        # Default + named: import x, { y } from 'z'
        for match in ES6_DEFAULT_NAMED_RE.finditer(source):
            module = match.group(3)
            is_relative = module.startswith(".") or module.startswith("/")
            names = [match.group(1)]
            names.extend(n.strip() for n in match.group(2).split(","))
            imports.append(ImportInfo(
                module=module,
                import_type="es6",
                is_relative=is_relative,
                names=names,
            ))
        
        # Side-effect import: import 'x'
        for match in SIDE_EFFECT_RE.finditer(source):
            # Only count if it's not already captured
            module = match.group(1)
            is_relative = module.startswith(".") or module.startswith("/")
            
            # Check if this was already captured
            already_captured = any(imp.module == module for imp in imports)
            if not already_captured:
                imports.append(ImportInfo(
                    module=module,
                    import_type="es6",
                    is_relative=is_relative,
                    names=[],
                ))
        
        # CommonJS require: const x = require('y')
        for match in CJS_REQUIRE_RE.finditer(source):
            module = match.group(2)
            is_relative = module.startswith(".") or module.startswith("/")
            
            names_str = match.group(1).strip()
            if names_str.startswith("{"):
                # Destructured import
                names = [n.strip() for n in names_str.strip("{}").split(",")]
            elif names_str:
                names = [names_str]
            else:
                names = []
            
            imports.append(ImportInfo(
                module=module,
                import_type="cjs",
                is_relative=is_relative,
                names=names,
            ))
        
        # Dynamic import: import('x')
        for match in DYNAMIC_IMPORT_RE.finditer(source):
            module = match.group(1)
            is_relative = module.startswith(".") or module.startswith("/")
            
            imports.append(ImportInfo(
                module=module,
                import_type="dynamic",
                is_relative=is_relative,
                names=[],
            ))
        
        return imports
    
    def _parse_exports(self, source: str) -> list[str]:
        """Parse export statements from source code.
        
        Args:
            source: JS/TS source code
        
        Returns:
            list[str]: List of exported names
        """
        exports = []
        
        for pattern in EXPORT_PATTERNS:
            for match in pattern.finditer(source):
                if match.lastindex and match.lastindex >= 1:
                    content = match.group(1)
                    if content:
                        # Handle { a, b } exports
                        if "{" in match.group(0):
                            for item in content.split(","):
                                name = item.strip().split(" as ")[0].strip()
                                if name:
                                    exports.append(name)
                        else:
                            exports.append(content.strip())
        
        return exports
    
    def resolve_import(
        self,
        import_info: ImportInfo,
        source_file: Path
    ) -> Path | None:
        """Resolve an import to an internal file path.
        
        For JS/TS, we only handle relative imports.
        
        Args:
            import_info: Import information
            source_file: The file containing the import
        
        Returns:
            Path: Resolved file path, or None if external/unresolvable
        """
        # Only resolve relative imports
        if not import_info.is_relative:
            return None
        
        return self._resolve_relative_import(import_info, source_file)
    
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
        module = import_info.module
        
        # Normalize the path (handle .. and .)
        source_dir = source_file.parent
        
        # Resolve the module path
        target = (source_dir / module).resolve()
        
        # Try different extensions
        extensions = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".mts"]
        
        # Direct file with extension
        for ext in extensions:
            test_path = target.with_suffix(ext)
            if test_path.exists() and test_path.is_file():
                if self._is_internal(test_path):
                    return test_path
        
        # Directory with index file
        if target.is_dir():
            for ext in extensions:
                index_path = target / f"index{ext}"
                if index_path.exists() and self._is_internal(index_path):
                    return index_path
        
        # Try adding each extension as a file
        for ext in extensions:
            test_path = target.with_suffix(ext)
            if test_path.exists() and self._is_internal(test_path):
                return test_path
        
        # Try as directory with index
        for ext in extensions:
            index_path = target / f"index{ext}"
            if index_path.exists() and self._is_internal(index_path):
                return index_path
        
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


def parse_js_file(root: Path, file_path: Path) -> JSFileInfo:
    """Parse a JS/TS file and extract imports.
    
    Args:
        root: Root directory of the repository
        file_path: Path to the JS/TS file
    
    Returns:
        JSFileInfo: Parsed information
    """
    parser = JSImportParser(root)
    return parser.parse_file(file_path)


def get_imports(root: Path, file_path: Path) -> list[ImportInfo]:
    """Get imports from a JS/TS file.
    
    Args:
        root: Root directory of the repository
        file_path: Path to the JS/TS file
    
    Returns:
        list[ImportInfo]: List of imports
    """
    parser = JSImportParser(root)
    file_info = parser.parse_file(file_path)
    return file_info.imports
