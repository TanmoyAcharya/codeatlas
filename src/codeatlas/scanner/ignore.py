"""Ignore file handling for codeatlas.

This module provides functionality to:
- Parse .gitignore files
- Apply default ignore patterns
- Check if files/directories should be ignored
"""

import re
from pathlib import Path
from typing import FrozenSet

from codeatlas.config import DEFAULT_IGNORES


class IgnoreMatcher:
    """Handles file and directory ignore matching.
    
    This class combines .gitignore patterns with default ignore patterns
    to determine which files should be excluded from scanning.
    """
    
    def __init__(self, root: Path, extra_ignores: FrozenSet[str] | None = None):
        """Initialize the ignore matcher.
        
        Args:
            root: Root directory of the repository
            extra_ignores: Additional ignore patterns (optional)
        """
        self.root = root.resolve()
        self._patterns: list[tuple[re.Pattern[str], bool]] = []
        self._default_ignores = DEFAULT_IGNORES.copy()
        
        if extra_ignores:
            self._default_ignores = self._default_ignores | extra_ignores
        
        # Load .gitignore if exists
        gitignore_path = self.root / ".gitignore"
        if gitignore_path.exists():
            self._load_gitignore(gitignore_path)
        
        # Add default ignores as patterns
        for pattern in self._default_ignores:
            self._add_pattern(pattern, is_negation=False)
    
    def _load_gitignore(self, path: Path) -> None:
        """Load and parse a .gitignore file.
        
        Args:
            path: Path to .gitignore file
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    
                    # Skip empty lines and comments
                    if not line or line.startswith("#"):
                        continue
                    
                    # Handle negations
                    is_negation = line.startswith("!")
                    if is_negation:
                        line = line[1:]
                    
                    self._add_pattern(line, is_negation)
        except (IOError, OSError):
            # Silently ignore if we can't read the file
            pass
    
    def _add_pattern(self, pattern: str, is_negation: bool) -> None:
        """Add a pattern to the matcher.
        
        Args:
            pattern: The gitignore pattern
            is_negation: Whether this is a negation pattern
        """
        # Convert gitignore pattern to regex
        # This is a simplified implementation covering common patterns
        
        # Handle directory-only patterns
        if pattern.endswith("/"):
            pattern = pattern[:-1]
            dir_only = True
        else:
            dir_only = False
        
        # Escape special regex characters except those used in gitignore
        regex_pattern = re.escape(pattern)
        
        # Convert gitignore wildcards to regex
        # ** matches any number of directories
        regex_pattern = regex_pattern.replace(r"\*\*", ".*")
        # * matches any characters except /
        regex_pattern = regex_pattern.replace(r"\*", "[^/]*")
        # ? matches any single character except /
        regex_pattern = regex_pattern.replace(r"\?", "[^/]")
        
        # Match the pattern at the start of a path component
        if not pattern.startswith("/"):
            regex_pattern = f"(?:^|/){regex_pattern}"
        
        # Handle directory-only matching
        if dir_only:
            regex_pattern = f"{regex_pattern}(?:/|$)"
        
        try:
            compiled = re.compile(regex_pattern)
            self._patterns.append((compiled, is_negation))
        except re.error:
            # Skip invalid patterns
            pass
    
    def should_ignore(self, path: Path) -> bool:
        """Check if a path should be ignored.
        
        Args:
            path: Path to check (relative or absolute)
        
        Returns:
            bool: True if the path should be ignored
        """
        # Resolve to absolute path and make relative to root
        try:
            abs_path = path.resolve()
            rel_path = abs_path.relative_to(self.root)
        except (ValueError, OSError):
            # If we can't make it relative, check if it's under root
            abs_path = path.resolve()
            rel_path = abs_path
        
        # Convert to string for matching
        path_str = str(rel_path)
        path_parts = path_str.replace("\\", "/").split("/")
        
        # Check each pattern
        # Default is False (not ignored), patterns set it to True
        # Negations (is_negation=True) can set it back to False
        ignored = False
        
        for pattern, is_negation in self._patterns:
            # Check full path
            if pattern.match(path_str):
                ignored = not is_negation if is_negation else True
            
            # Check each part (for directory-level patterns)
            for part in path_parts:
                if pattern.match(part):
                    ignored = not is_negation if is_negation else True
        
        return ignored
    
    def is_ignored_dir(self, path: Path) -> bool:
        """Check if a directory should be ignored (for pruning).
        
        Args:
            path: Directory path to check
        
        Returns:
            bool: True if the directory should be ignored
        """
        # Make relative to root
        try:
            rel_path = path.resolve().relative_to(self.root)
        except ValueError:
            return True
        
        path_str = str(rel_path).replace("\\", "/")
        
        for pattern, is_negation in self._patterns:
            if pattern.match(path_str):
                return not is_negation if is_negation else True
            
            # Also check the directory name itself
            if path.name and pattern.match(path.name):
                return not is_negation if is_negation else True
        
        return False


def load_ignore_patterns(root: Path) -> IgnoreMatcher:
    """Load ignore patterns from .gitignore and defaults.
    
    Args:
        root: Root directory of the repository
    
    Returns:
        IgnoreMatcher: Configured ignore matcher
    """
    return IgnoreMatcher(root)


def create_ignore_matcher(
    root: Path,
    extra_ignores: FrozenSet[str] | None = None
) -> IgnoreMatcher:
    """Create an ignore matcher with optional extra ignores.
    
    Args:
        root: Root directory of the repository
        extra_ignores: Additional patterns to ignore
    
    Returns:
        IgnoreMatcher: Configured ignore matcher
    """
    return IgnoreMatcher(root, extra_ignores)
