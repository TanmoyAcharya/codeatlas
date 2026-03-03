"""Language detection utilities for codeatlas.

This module provides functionality to detect the programming language
of source files based on their extensions.
"""

from pathlib import Path
from typing import FrozenSet

from codeatlas.config import (
    PYTHON_EXTENSIONS,
    JS_TS_EXTENSIONS,
    get_language_by_extension,
    is_supported_file,
)


class LanguageDetector:
    """Detects programming languages from source files."""
    
    def __init__(self):
        """Initialize the language detector."""
        self._extensions: dict[str, str] = {}
        
        # Build extension to language mapping
        for ext in PYTHON_EXTENSIONS:
            self._extensions[ext.lower()] = "py"
        for ext in JS_TS_EXTENSIONS:
            lang = "ts" if ext.lower() in {".ts", ".tsx", ".mts"} else "js"
            self._extensions[ext.lower()] = lang
    
    def detect(self, path: Path) -> str | None:
        """Detect the language of a file based on its extension.
        
        Args:
            path: Path to the source file
        
        Returns:
            Language identifier ('py', 'js', 'ts') or None if unsupported
        """
        ext = path.suffix.lower()
        return self._extensions.get(ext)
    
    def is_supported(self, path: Path) -> bool:
        """Check if a file is supported based on its extension.
        
        Args:
            path: Path to check
        
        Returns:
            bool: True if the file is supported
        """
        return is_supported_file(path)
    
    def get_language_stats(
        self, 
        files: list[Path]
    ) -> dict[str, int]:
        """Get language statistics from a list of files.
        
        Args:
            files: List of file paths
        
        Returns:
            Dictionary mapping language to file count
        """
        stats: dict[str, int] = {}
        
        for file_path in files:
            lang = self.detect(file_path)
            if lang:
                stats[lang] = stats.get(lang, 0) + 1
        
        return stats


# Global detector instance
_detector: LanguageDetector | None = None


def get_detector() -> LanguageDetector:
    """Get the global language detector instance.
    
    Returns:
        LanguageDetector: The singleton detector
    """
    global _detector
    if _detector is None:
        _detector = LanguageDetector()
    return _detector


def detect_language(path: Path) -> str | None:
    """Detect language from a file path.
    
    Args:
        path: Path to the source file
    
    Returns:
        Language identifier or None
    """
    return get_detector().detect(path)


def is_supported(path: Path) -> bool:
    """Check if a file is supported.
    
    Args:
        path: Path to check
    
    Returns:
        bool: True if supported
    """
    return get_detector().is_supported(path)
