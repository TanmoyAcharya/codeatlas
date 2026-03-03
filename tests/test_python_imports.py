"""Tests for Python import parser."""

import pytest
import tempfile
import os
from pathlib import Path

from codeatlas.parsers.python_imports import PythonImportParser, ImportInfo, PythonFileInfo


class TestPythonImportParser:
    """Tests for PythonImportParser."""
    
    @pytest.fixture
    def temp_root(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    def test_parse_simple_import(self, temp_root):
        """Test parsing a simple import statement."""
        # Create a test file
        test_file = temp_root / "test.py"
        test_file.write_text("import os\nimport sys\n")
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert result.loc == 2
        assert len(result.imports) == 2
        assert result.imports[0].module == "os"
        assert result.imports[0].is_from == False
        assert result.imports[1].module == "sys"
    
    def test_parse_from_import(self, temp_root):
        """Test parsing from...import statements."""
        test_file = temp_root / "test.py"
        test_file.write_text("from os import path, makedirs\nfrom typing import List, Dict\n")
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 2
        assert result.imports[0].is_from == True
        assert result.imports[0].module == "os"
        assert "path" in result.imports[0].names
        assert "makedirs" in result.imports[0].names
    
    def test_parse_relative_import(self, temp_root):
        """Test parsing relative import statements."""
        test_file = temp_root / "test.py"
        test_file.write_text("from . import module\nfrom ..package import something\n")
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 2
        assert result.imports[0].is_relative == True
        assert result.imports[0].level == 1
        assert result.imports[1].is_relative == True
        assert result.imports[1].level == 2
    
    def test_complexity_calculation(self, temp_root):
        """Test complexity calculation."""
        test_file = temp_root / "test.py"
        test_file.write_text("""
if x:
    for i in range(10):
        while True:
            pass

def func():
    with open('file') as f:
        pass

try:
    pass
except Exception:
    pass
""")
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        # Should have multiple complexity indicators
        assert result.complexity > 0
    
    def test_resolve_absolute_import(self, temp_root):
        """Test resolving absolute imports to internal files."""
        # Create a module structure
        (temp_root / "mymodule.py").write_text("x = 1")
        
        test_file = temp_root / "test.py"
        test_file.write_text("import mymodule\n")
        
        parser = PythonImportParser(temp_root)
        import_info = ImportInfo(
            module="mymodule",
            names=["mymodule"],
            is_from=False,
            is_relative=False,
            level=0,
        )
        
        resolved = parser.resolve_import(import_info, test_file)
        assert resolved is not None
        assert resolved.name == "mymodule.py"
    
    def test_resolve_relative_import(self, temp_root):
        """Test resolving relative imports."""
        # Create directory structure
        (temp_root / "pkg").mkdir()
        (temp_root / "pkg" / "module.py").write_text("x = 1")
        (temp_root / "pkg" / "test.py").write_text("from . import module\n")
        
        parser = PythonImportParser(temp_root)
        
        test_file = temp_root / "pkg" / "test.py"
        import_info = ImportInfo(
            module="module",
            names=["module"],
            is_from=True,
            is_relative=True,
            level=1,
        )
        
        resolved = parser.resolve_import(import_info, test_file)
        assert resolved is not None
    
    def test_complexity_with_no_code(self, temp_root):
        """Test complexity with empty or minimal code."""
        test_file = temp_root / "test.py"
        test_file.write_text("")  # Empty file
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert result.complexity == 0
        assert result.loc == 0
    
    def test_loc_counting(self, temp_root):
        """Test LOC counting."""
        test_file = temp_root / "test.py"
        test_file.write_text("line1\nline2\n\nline3\n")
        
        parser = PythonImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert result.loc == 3  # Only non-empty lines


class TestImportInfo:
    """Tests for ImportInfo dataclass."""
    
    def test_creation(self):
        """Test creating an ImportInfo object."""
        imp = ImportInfo(
            module="os",
            names=["path"],
            is_from=True,
            is_relative=False,
            level=0,
        )
        
        assert imp.module == "os"
        assert "path" in imp.names
        assert imp.is_from == True
        assert imp.is_relative == False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
