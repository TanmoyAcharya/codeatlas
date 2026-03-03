"""Tests for JavaScript/TypeScript import parser."""

import pytest
import tempfile
from pathlib import Path

from codeatlas.parsers.js_imports import JSImportParser, ImportInfo, JSFileInfo


class TestJSImportParser:
    """Tests for JSImportParser."""
    
    @pytest.fixture
    def temp_root(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)
    
    def test_parse_es6_import_default(self, temp_root):
        """Test parsing ES6 default imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("import React from 'react';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 1
        assert result.imports[0].module == "react"
        assert result.imports[0].import_type == "es6"
        assert result.imports[0].is_relative == False
    
    def test_parse_es6_import_named(self, temp_root):
        """Test parsing ES6 named imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("import { useState, useEffect } from 'react';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 1
        assert result.imports[0].module == "react"
        assert "useState" in result.imports[0].names
        assert "useEffect" in result.imports[0].names
    
    def test_parse_es6_import_namespace(self, temp_root):
        """Test parsing ES6 namespace imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("import * as Utils from './utils';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 1
        assert result.imports[0].module == "./utils"
        assert result.imports[0].is_relative == True
    
    def test_parse_commonjs_require(self, temp_root):
        """Test parsing CommonJS require statements."""
        test_file = temp_root / "test.js"
        test_file.write_text("const fs = require('fs');\nconst { join } = require('path');\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 2
        assert result.imports[0].module == "fs"
        assert result.imports[0].import_type == "cjs"
        assert result.imports[1].module == "path"
    
    def test_parse_relative_import(self, temp_root):
        """Test parsing relative imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("import Component from './Component';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 1
        assert result.imports[0].is_relative == True
        assert result.imports[0].module == "./Component"
    
    def test_complexity_calculation(self, temp_root):
        """Test complexity calculation."""
        test_file = temp_root / "test.js"
        test_file.write_text("""
if (x) {
    for (let i = 0; i < 10; i++) {
        while (true) {
            doSomething();
        }
    }
}

function test() {
    try {
        something();
    } catch (e) {
        console.log(e);
    }
}

const a = b && c || d;
const result = condition ? true : false;
""")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        # Should have multiple complexity indicators
        assert result.complexity > 0
    
    def test_loc_counting(self, temp_root):
        """Test LOC counting."""
        test_file = temp_root / "test.js"
        test_file.write_text("line1\nline2\n\nline3\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert result.loc == 3  # Only non-empty lines
    
    def test_parse_side_effect_import(self, temp_root):
        """Test parsing side-effect imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("import './styles.css';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) == 1
        # Side-effect imports should have empty names
    
    def test_parse_dynamic_import(self, temp_root):
        """Test parsing dynamic imports."""
        test_file = temp_root / "test.js"
        test_file.write_text("const module = await import('./dynamic');\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) >= 1
        # Dynamic imports may or may not be captured depending on regex
    
    def test_resolve_relative_import(self, temp_root):
        """Test resolving relative imports to files."""
        # Create directory structure
        (temp_root / "src").mkdir()
        (temp_root / "src" / "utils.js").write_text("export const foo = 1;")
        (temp_root / "src" / "test.js").write_text("import { foo } from './utils';")
        
        parser = JSImportParser(temp_root)
        
        test_file = temp_root / "src" / "test.js"
        import_info = ImportInfo(
            module="./utils",
            import_type="es6",
            is_relative=True,
            names=["foo"],
        )
        
        resolved = parser.resolve_import(import_info, test_file)
        assert resolved is not None
    
    def test_complexity_with_no_code(self, temp_root):
        """Test complexity with empty or minimal code."""
        test_file = temp_root / "test.js"
        test_file.write_text("")  # Empty file
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert result.complexity == 0
        assert result.loc == 0
    
    def test_parse_typescript_import(self, temp_root):
        """Test parsing TypeScript imports."""
        test_file = temp_root / "test.ts"
        test_file.write_text("import { Type } from './types';\nimport Vue from 'vue';\n")
        
        parser = JSImportParser(temp_root)
        result = parser.parse_file(test_file)
        
        assert len(result.imports) >= 1
        assert result.loc >= 1


class TestImportInfo:
    """Tests for ImportInfo dataclass."""
    
    def test_creation(self):
        """Test creating an ImportInfo object."""
        imp = ImportInfo(
            module="react",
            import_type="es6",
            is_relative=False,
            names=["Component"],
        )
        
        assert imp.module == "react"
        assert "Component" in imp.names
        assert imp.import_type == "es6"
        assert imp.is_relative == False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
