"""
Test basic functionality of the scanner modules.
"""

import pytest
from pathlib import Path


def test_imports():
    """Test that all main modules can be imported."""
    from scanner import GitHubSearcher, CheckovRunner, DataExporter
    
    assert GitHubSearcher is not None
    assert CheckovRunner is not None
    assert DataExporter is not None


def test_config_exists():
    """Test that config.yaml exists."""
    config_path = Path("config.yaml")
    assert config_path.exists(), "config.yaml not found"


def test_directories_exist():
    """Test that required directories exist."""
    assert Path("data/repos").exists()
    assert Path("data/results").exists()
    assert Path("data/reports").exists()
    assert Path("src/scanner").exists()


def test_exporter_initialization():
    """Test DataExporter initialization."""
    from scanner import DataExporter
    
    exporter = DataExporter(output_dir="data/results")
    assert exporter.output_dir.exists()


# Note: We don't test GitHub searcher or Checkov runner here
# as they require GitHub token and actual repos to scan.
# Those should be tested manually.
