"""
Terraform Security Scanner
===========================

A tool for scanning Terraform repositories for security misconfigurations
using Checkov and ML models. Built for Cloud Safety curriculum research project.

Author: Konrad Springer
"""

__version__ = "0.2.0"
__author__ = "Konrad Springer"

from .github_searcher import GitHubSearcher
from .checkov_runner import CheckovRunner
from .exporter import DataExporter
from .ml_predictor import MLPredictor
from .comparator import ScanComparator
from .visualizer import ComparisonVisualizer

__all__ = [
    "GitHubSearcher", 
    "CheckovRunner", 
    "DataExporter",
    "MLPredictor",
    "ScanComparator",
    "ComparisonVisualizer",
]
