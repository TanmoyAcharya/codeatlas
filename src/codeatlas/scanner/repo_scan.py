"""Repository scanning utilities for codeatlas.

This module provides functionality to:
- Scan the repository for source files
- Count lines of code
- Generate file tree structure
- Detect entry points
"""

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator

from codeatlas.scanner.ignore import IgnoreMatcher
from codeatlas.scanner.language_detect import LanguageDetector, get_detector
from codeatlas.config import ENTRY_POINT_PATTERNS


@dataclass
class FileInfo:
    """Information about a scanned file."""
    path: Path  # Relative to repo root
    absolute_path: Path  # Absolute path
    language: str
    loc: int  # Lines of code (non-empty, non-whitespace)
    is_entry_point: bool = False


@dataclass
class ScanResult:
    """Result of scanning a repository."""
    root: Path
    files: list[FileInfo] = field(default_factory=list)
    scanned_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    language_stats: dict[str, int] = field(default_factory=dict)
    entry_points: list[Path] = field(default_factory=list)
    
    @property
    def file_count(self) -> int:
        """Get total file count."""
        return len(self.files)
    
    @property
    def languages(self) -> list[str]:
        """Get sorted list of detected languages."""
        return sorted(self.language_stats.keys())


class RepoScanner:
    """Scans a repository for source files."""
    
    def __init__(self, root: Path | str | None = None):
        """Initialize the scanner.
        
        Args:
            root: Root directory of the repository (defaults to current dir)
        """
        self.root = Path(root) if root else Path.cwd()
        self.detector = get_detector()
        self._ignore_matcher: IgnoreMatcher | None = None
    
    @property
    def ignore_matcher(self) -> IgnoreMatcher:
        """Get or create the ignore matcher."""
        if self._ignore_matcher is None:
            self._ignore_matcher = IgnoreMatcher(self.root)
        return self._ignore_matcher
    
    def _count_loc(self, path: Path) -> int:
        """Count lines of code in a file.
        
        Counts non-empty, non-whitespace lines.
        
        Args:
            path: Path to the file
        
        Returns:
            int: Number of lines of code
        """
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return sum(
                    1 for line in f 
                    if line.strip()  # Non-empty, non-whitespace
                )
        except (IOError, OSError):
            return 0
    
    def _is_entry_point(self, rel_path: Path) -> bool:
        """Check if a file is an entry point.
        
        Args:
            rel_path: Relative path to check
        
        Returns:
            bool: True if this is an entry point
        """
        path_str = str(rel_path).replace("\\", "/")
        
        # Check exact matches and patterns
        for pattern in ENTRY_POINT_PATTERNS:
            # Handle wildcards
            if "*" in pattern:
                # Simple wildcard matching
                parts = pattern.split("*")
                if all(part in path_str for part in parts if part):
                    return True
            elif path_str == pattern or path_str.endswith("/" + pattern):
                return True
        
        return False
    
    def scan(self) -> ScanResult:
        """Scan the repository for source files.
        
        Returns:
            ScanResult: Scan results including files and metadata
        """
        result = ScanResult(root=self.root)
        
        # Walk the directory tree
        for file_path in self._iter_files():
            rel_path = file_path.relative_to(self.root)
            
            # Detect language
            language = self.detector.detect(file_path)
            if not language:
                continue
            
            # Count lines of code
            loc = self._count_loc(file_path)
            
            # Check if entry point
            is_entry = self._is_entry_point(rel_path)
            
            # Create file info
            file_info = FileInfo(
                path=rel_path,
                absolute_path=file_path,
                language=language,
                loc=loc,
                is_entry_point=is_entry,
            )
            
            result.files.append(file_info)
            
            # Update stats
            result.language_stats[language] = result.language_stats.get(language, 0) + 1
            
            if is_entry:
                result.entry_points.append(rel_path)
        
        # Sort files by path for deterministic output
        result.files.sort(key=lambda f: str(f.path))
        result.entry_points.sort(key=str)
        
        return result
    
    def _iter_files(self) -> Iterator[Path]:
        """Iterate over all files in the repository.
        
        Yields:
            Path: Absolute path to each supported file
        """
        for root, dirs, files in os.walk(self.root):
            root_path = Path(root)
            
            # Filter out ignored directories (in-place to prune traversal)
            dirs[:] = [
                d for d in dirs 
                if not self.ignore_matcher.is_ignored_dir(root_path / d)
            ]
            
            # Process files
            for filename in files:
                file_path = root_path / filename
                
                # Skip ignored files
                if self.ignore_matcher.should_ignore(file_path):
                    continue
                
                # Only process supported files
                if not self.detector.is_supported(file_path):
                    continue
                
                yield file_path
    
    def generate_tree(self, max_depth: int | None = None) -> str:
        """Generate a tree representation of the repository.
        
        Args:
            max_depth: Maximum depth to traverse (None for unlimited)
        
        Returns:
            str: Tree representation
        """
        scan_result = self.scan()
        return self._build_tree_string(scan_result.files, max_depth)
    
    def _build_tree_string(
        self, 
        files: list[FileInfo], 
        max_depth: int | None = None
    ) -> str:
        """Build a tree string from file list.
        
        Args:
            files: List of files
            max_depth: Maximum depth
        
        Returns:
            str: Tree representation
        """
        lines: list[str] = []
        
        # Build directory structure
        dirs: dict[str, set] = {}
        for file_info in files:
            parts = str(file_info.path).replace("\\", "/").split("/")
            
            # Add to parent directories
            for i in range(1, len(parts)):
                parent = "/".join(parts[:i])
                if parent not in dirs:
                    dirs[parent] = set()
                dirs[parent].add(parts[i])
        
        # Sort directories
        sorted_dirs = sorted(dirs.keys())
        
        # Simple tree generation - just list files with indentation
        for file_info in files:
            parts = str(file_info.path).replace("\\", "/").split("/")
            
            # Check depth
            if max_depth and len(parts) > max_depth:
                continue
            
            indent = "  " * (len(parts) - 1)
            filename = parts[-1]
            lines.append(f"{indent}{filename}")
        
        return "\n".join(lines)


def scan_repository(root: Path | str | None = None) -> ScanResult:
    """Scan a repository and return results.
    
    Args:
        root: Root directory (defaults to current directory)
    
    Returns:
        ScanResult: Scan results
    """
    scanner = RepoScanner(root)
    return scanner.scan()


def generate_tree(root: Path | str | None = None, max_depth: int | None = None) -> str:
    """Generate a tree representation of the repository.
    
    Args:
        root: Root directory (defaults to current directory)
        max_depth: Maximum depth
    
    Returns:
        str: Tree representation
    """
    scanner = RepoScanner(root)
    return scanner.generate_tree(max_depth)
